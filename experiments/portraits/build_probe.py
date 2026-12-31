"""Build mod/fu_portraits: a trial of 2D art in place of the 3D characters. Load it after fu_play.

    python experiments/portraits/build_probe.py [--art FOLDER]

A gallery opens over the map and shows a character of each kind, with the cameras that the game uses:
  card    one flat card inside the portrait renderer, including a colour chart
  layers  a stack of cards: skin, clothes, face, hair. The skin and hair genes of the character
          colour the grey layers, and clothes follow the role.
The interface files of the game's windows are not touched, so the cards show wherever a character does.
--art: the folder with the pilot pictures of ART.md. See data/portraits.yaml for the gallery and shared coats.
"""
import argparse
import io
import shutil
import struct
import sys
from pathlib import Path
from string import Template

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# Keep the portrait trial ahead of the unrelated tools/trial.py.
sys.path.insert(1, str(HERE.parents[1] / "tools"))
from paths import GAME_DIR, MOD_DIR  # noqa: E402

import cut_art  # noqa: E402
import placeholder_art as art  # noqa: E402
import special_cards  # noqa: E402
from portrait_table import TABLE, pilot, validate  # noqa: E402

OUT = MOD_DIR / "fu_portraits"
VARIANTS = 3
LAYERS = TABLE['layers']
FOLDER = "in_game/gfx/models/portraits/fu_cards"
BODIES = {"m": "male_body/male_body.mesh", "f": "female_body/female_body.mesh"}


# ---------------------------------------------------------------- .mesh files
def read_mesh(path):
    """[('prop', name, type, values) | ('obj', depth, name)] in file order."""
    b, p, out = path.read_bytes(), 4, []
    assert b[:4] == b"@@b@", path
    while p < len(b):
        if b[p:p + 1] == b"!":
            n = b[p + 1]
            name, p = b[p + 2:p + 2 + n].decode("latin1"), p + 2 + n
            kind, count, p = chr(b[p]), struct.unpack_from("<I", b, p + 1)[0], p + 5
            if kind == "s":
                values = []
                for _ in range(count):
                    size = struct.unpack_from("<I", b, p)[0]
                    values.append(b[p + 4:p + 4 + size])
                    p += 4 + size
            else:
                values, p = struct.unpack_from(f"<{count}{kind}", b, p), p + 4 * count
            out.append(("prop", name, kind, values))
        else:
            depth = 0
            while b[p:p + 1] == b"[":
                depth, p = depth + 1, p + 1
            end = b.index(b"\0", p)
            out.append(("obj", depth, b[p:end].decode("latin1")))
            p = end + 1
    return out


def write_mesh(path, records):
    out = bytearray(b"@@b@")
    for r in records:
        if r[0] == "obj":
            out += b"[" * r[1] + r[2].encode("latin1") + b"\0"
            continue
        _, name, kind, values = r
        out += b"!" + bytes([len(name)]) + name.encode("latin1") + kind.encode() + struct.pack("<I", len(values))
        if kind == "s":
            for v in values:
                out += struct.pack("<I", len(v)) + v
        else:
            out += struct.pack(f"<{len(values)}{kind}", *values)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)


def card_mesh(body):
    """Four corners. The shader ignores where they are and spreads them over the whole picture, but the game
    wants triangles with an area, or it cannot tell how large a copy of the texture to load.

    The bones are copied from the body, so that the card can share its pose.
    """
    src = read_mesh(body)
    start = next(i for i, r in enumerate(src) if r[0] == "obj" and r[2] == "skeleton")
    end = next((i for i, r in enumerate(src) if i > start and r[0] == "obj" and r[1] <= src[start][1]), len(src))
    bones = src[start:end]
    at = next(i for i, r in enumerate(bones) if r[0] == "obj" and r[2] == "bn_neck_base")
    neck = next(r[3][0] for r in bones[at:] if r[0] == "prop" and r[1] == "ix")
    f, i = (lambda n, v: ("prop", n, "f", v)), (lambda n, v: ("prop", n, "i", v))
    return [i("pdxasset", (1, 0)), ("obj", 1, "object"), ("obj", 2, "fu_cardShape"), ("obj", 3, "mesh"),
            f("p", (-30.0, 34.0, 0.0, 30.0, 34.0, 0.0, -30.0, -56.0, 0.0, 30.0, -56.0, 0.0)), f("n", (0.0, 0.0, -1.0) * 4), f("ta", (1.0, 0.0, 0.0, 1.0) * 4),
            f("u0", (0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0, 1.0)), i("tri", (0, 2, 1, 2, 3, 1)),
            f("boundingsphere", (0.0, 0.0, 0.0, 60.0)),
            ("obj", 4, "aabb"), f("min", (-40.0, -56.0, -12.0)), f("max", (40.0, 36.0, 12.0)),
            ("obj", 4, "material"), ("prop", "shader", "s", [b"fu_card\0"]),
            ("obj", 4, "skin"), i("bones", (1,)), i("ix", (neck, -1, -1, -1) * 4), f("w", (1.0, 0.0, 0.0, 0.0) * 4),
            *bones, ("obj", 1, "locator")]


# ---------------------------------------------------------------- textures
def bleed(im):
    """The picture's colours without alpha, carried on into the empty pixels. Compression and smaller copies mix
    neighbours, so whatever lies under the empty pixels would show as specks along the edge."""
    pixels = np.asarray(im, dtype=np.float32) / 255
    alpha, (w, h) = pixels[..., 3:], im.size
    weighted = np.concatenate([pixels[..., :3] * alpha, alpha], axis=2)

    def spread(r):
        size = max(1, w // r), max(1, h // r)
        return np.stack([np.asarray(Image.fromarray(weighted[..., c]).resize(size, Image.BOX).resize((w, h), Image.BILINEAR))
                         for c in range(4)], axis=2)
    filled = np.zeros_like(pixels[..., :3])
    for r in (512, 128, 32, 8, 2):          # the nearest colours win
        s = spread(r)
        share = np.clip(s[..., 3:] * 50, 0, 1)
        filled = filled * (1 - share) + s[..., :3] / np.maximum(s[..., 3:], 1e-6) * share
    out = pixels[..., :3] * alpha + filled * (1 - alpha)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))


def save_dds(im, path):
    """DXT5 with all smaller copies; the small heads would flicker without them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    im, levels = im.convert("RGBA"), []
    w, h = size = im.size
    colour, alpha = bleed(im), im.getchannel("A")
    while True:
        level = colour.resize(size, Image.BOX)
        level.putalpha(alpha.resize(size, Image.BOX))
        buf = io.BytesIO()
        level.save(buf, "DDS", pixel_format="DXT5")
        levels.append(buf.getvalue()[128:])
        if size == (1, 1):
            break
        size = (max(1, size[0] // 2), max(1, size[1] // 2))
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0xA1007, h, w, len(levels[0]), 0, len(levels))
    head += struct.pack("<2I4s5I", 32, 4, b"DXT5", 0, 0, 0, 0, 0) + struct.pack("<5I", 0x401008, 0, 0, 0, 0)
    assert len(head) == 128
    path.write_bytes(head + b"".join(levels))


# ---------------------------------------------------------------- texts of the mod
SHADER_TEMPLATE = Template("""Includes = {
	"cw/pdxmesh.fxh"
	"cw/utility.fxh"
	"cw/camera.fxh"
}

PixelShader =
{
	TextureSampler DiffuseMap
	{
		Index = 0
		MagFilter = "Linear"
		MinFilter = "Linear"
		MipFilter = "Linear"
		SampleModeU = "Clamp"
		SampleModeV = "Clamp"
	}
	TextureSampler RaceRamp
	{
		Index = 1
		MagFilter = "Linear"
		MinFilter = "Linear"
		MipFilter = "Linear"
		SampleModeU = "Clamp"
		SampleModeV = "Clamp"
	}
	TextureSampler SkinMask
	{
		Index = 2
		MagFilter = "Linear"
		MinFilter = "Linear"
		MipFilter = "Linear"
		SampleModeU = "Clamp"
		SampleModeV = "Clamp"
	}

	VertexStruct PS_COLOR_SSAO
	{
		float4 Color : PDX_COLOR0;
		float4 SSAOColor : PDX_COLOR1;
	};
}

# The beginning of the portrait constants of jomini/portrait.shader
ConstantBuffer( 5 )
{
	float4 		vPaletteColorSkin;
	float4 		vPaletteColorEyes;
	float4 		vPaletteColorHair;
};

VertexStruct VS_OUTPUT_FU_CARD
{
	float4 Position	: PDX_POSITION;
	float2 UV0		: TEXCOORD0;
};

VertexShader =
{
	MainCode VS_fu_card
	{
		Input = "VS_INPUT_PDXMESHSTANDARD"
		Output = "VS_OUTPUT_FU_CARD"
		Code
		[[
			// The card stands at the base of the neck, the zero point of the body. Units are centimetres of the 3D body.
			static const float CARD_HALF = 150.0f;		// covers the whole picture with every camera
			#if defined( FU_LAYER_3 )
			static const float CARD_TOWARDS = 38.0f;
			#elif defined( FU_LAYER_2 )
			static const float CARD_TOWARDS = 37.0f;
			#elif defined( FU_LAYER_1 )
			static const float CARD_TOWARDS = 36.0f;
			#else
			static const float CARD_TOWARDS = 35.0f;	// in front of the body, clothes and hats
			#endif
			static const float ART_TOP = 34.0f;			// above the neck
			static const float2 ART_SIZE = float2( 60.0f, 90.0f );

			PDX_MAIN
			{
				VS_OUTPUT_FU_CARD Out;
				Input.Position = vec3( 0.0f );
				float3 Neck = PdxMeshVertexShaderStandard( Input ).WorldSpacePos;
				float2 Corner = ( Input.UV0 - 0.5f ) * float2( 2.0f, -2.0f ) * CARD_HALF;

				// Nearer to the camera and smaller by the same share: looks as if it stood at the neck
				float Far = dot( Neck - CameraPosition, CameraLookAtDir );
				float Share = ( Far - CARD_TOWARDS ) / Far;
				float3 CardPos = CameraPosition + ( Neck - CameraPosition ) * Share;
				CardPos += ( CameraRightDir * Corner.x + CameraUpDir * Corner.y ) * Share;

				Out.Position = FixProjectionAndMul( ViewProjectionMatrix, float4( CardPos, 1.0f ) );
				Out.UV0 = float2( Corner.x / ART_SIZE.x + 0.5f, ( ART_TOP - Corner.y ) / ART_SIZE.y );
				return Out;
			}
		]]
	}
}

PixelShader =
{
	MainCode PS_fu_card
	{
		Input = "VS_OUTPUT_FU_CARD"
		Output = "PS_COLOR_SSAO"
		Code
		[[
			PDX_MAIN
			{
				PS_COLOR_SSAO Out;
				float4 Art = PdxTex2D( DiffuseMap, Input.UV0 );
				float2 Inside = step( vec2( 0.0f ), Input.UV0 ) * step( Input.UV0, vec2( 1.0f ) );
				Art.a *= Inside.x * Inside.y;$face_clip

				#if defined( FU_TINT_SKIN )
					// The skin gene says how light the skin is; the ramp of the race says what that does to the painted
					// colours (stored halved); the mask leaves out eyes and tusks
					float Light = sqrt( saturate( dot( vPaletteColorSkin.rgb, float3( 0.2126f, 0.7152f, 0.0722f ) ) ) );
					float3 Factor = 2.0f * PdxTex2DLod0( RaceRamp, float2( Light, 0.5f ) ).rgb;
					Art.rgb *= lerp( vec3( 1.0f ), Factor, PdxTex2D( SkinMask, Input.UV0 ).r );
				#elif defined( FU_TINT_HAIR )
					Art.rgb *= vPaletteColorHair.rgb;
				#endif

				// The renderer brightens everything about 2.5 times after this shader. Undo it, so that the art keeps its
				// own colours. Measured with the chart of greys, see calibration() in placeholder_art.py.
				Art.rgb *= 0.47f - 0.25f * Art.rgb + 0.20f * Art.rgb * Art.rgb;

				#if defined( FU_LAYER_1 ) || defined( FU_LAYER_2 ) || defined( FU_LAYER_3 )
					Out.Color = Art;									// blended over the layers behind
				#else
					// Nothing is blended here: empty pixels of the art erase the 3D figure behind the card
					Out.Color = float4( Art.rgb * Art.a, Art.a );
				#endif
				Out.SSAOColor = vec4( 0.0f );
				return Out;
			}
		]]
	}
}

BlendState fu_card_blend
{
	BlendEnable = no
	WriteMask = "RED|GREEN|BLUE|ALPHA"
}

BlendState fu_layer_blend
{
	BlendEnable = yes
	SourceBlend = "SRC_ALPHA"
	DestBlend = "INV_SRC_ALPHA"
	SourceAlpha = "ONE"
	DestAlpha = "INV_SRC_ALPHA"
	WriteMask = "RED|GREEN|BLUE|ALPHA"
}

DepthStencilState fu_layer_depth
{
	DepthWriteEnable = no
}

RasterizerState fu_card_no_culling
{
	CullMode = "none"
}

Effect fu_card
{
	VertexShader = "VS_fu_card"
	PixelShader = "PS_fu_card"
	BlendState = "fu_card_blend"
	RasterizerState = "fu_card_no_culling"
}

Effect fu_card_skin
{
	VertexShader = "VS_fu_card"
	PixelShader = "PS_fu_card"
	BlendState = "fu_card_blend"
	RasterizerState = "fu_card_no_culling"
	Defines = { "FU_TINT_SKIN" }
}

Effect fu_layer_1
{
	VertexShader = "VS_fu_card"
	PixelShader = "PS_fu_card"
	BlendState = "fu_layer_blend"
	DepthStencilState = "fu_layer_depth"
	RasterizerState = "fu_card_no_culling"
	Defines = { "FU_LAYER_1" }
}

Effect fu_layer_2
{
	VertexShader = "VS_fu_card"
	PixelShader = "PS_fu_card"
	$face_state
	RasterizerState = "fu_card_no_culling"
	Defines = { "FU_LAYER_2" }
}

Effect fu_layer_3_hair
{
	VertexShader = "VS_fu_card"
	PixelShader = "PS_fu_card"
	BlendState = "fu_layer_blend"
	DepthStencilState = "fu_layer_depth"
	RasterizerState = "fu_card_no_culling"
	Defines = { "FU_LAYER_3" "FU_TINT_HAIR" }
}
""")

# Placeholder facial details use soft blending. A solid foreground must instead
# write depth like the base card, but only inside its silhouette. Otherwise a
# later coat draw covers the beard, or a transparent square hides the coat.
SHADER = SHADER_TEMPLATE.substitute(
    face_clip='', face_state='BlendState = "fu_layer_blend"\n\tDepthStencilState = "fu_layer_depth"')
FOREGROUND_SHADER = SHADER_TEMPLATE.substitute(
    face_clip="""
				#if defined( FU_LAYER_2 )
					clip( Art.a - 0.5f );
					Art.a = 1.0f;
				#endif""", face_state='BlendState = "fu_card_blend"')


def race_test(race):
    return f"culture ?= {{ has_culture_group = culture_group:fu_{race}_group }}"


def write(rel, text, bom=True):
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8-sig" if bom else "utf-8", newline="\n")


def cards(pictures, whole, layered, special, *, cutout=False):
    """Assets, accessories, genes and portrait modifiers of the card technique.
    pictures: (group, sex, number), whole: races that are one card, layered: {race: {layer: group}}"""
    folder = FOLDER
    for sex, body in BODIES.items():
        write_mesh(OUT / folder / f"fu_card_{sex}.mesh", card_mesh(GAME_DIR / "in_game/gfx/models/portraits" / body))
    assets, accessories = [], []
    for race, sex, n in pictures:
        key, layer = f"fu_card_{race}_{sex}_{n}", race.partition("-")[2]
        properties, mask = (f"{race}_ramp", f"{race}_{sex}_{n}_mask") if layer == "skin" else (f"{race}_{sex}_{n}",) * 2
        assets.append(f"""pdxmesh = {{
	name = "{key}_mesh"
	file = "fu_card_{sex}.mesh"
	meshsettings = {{
		name = "fu_cardShape"
		index = 0
		texture_diffuse = "{race}_{sex}_{n}.dds"
		texture_normal = "{mask}.dds"
		texture_specular = "{properties}.dds"
		shader = "{LAYERS[layer]['shader'] if layer else 'fu_card'}"
		shader_file = "gfx/FX/fu_card.shader"
	}}
}}
entity = {{
	name = "{key}_entity"
	pdxmesh = "{key}_mesh"
}}
""")
        accessories.append(f'{key} = {{ entity = {{ required_tags = "" shared_pose_entity = torso entity = {key}_entity }} }}\n')
    write(f"{folder}/fu_cards.asset", "".join(assets))
    write("main_menu/gfx/portraits/accessories/fu_cards.txt", "".join(accessories))
    write("loading_screen/gfx/FX/fu_card.shader", FOREGROUND_SHADER if cutout else SHADER, bom=False)
    genes, modifiers = [], []
    choices, exclusions = special_cards.overrides(special)
    stacks(pictures, layered, exclusions)
    for i, race in enumerate([*whole, *choices]):
        subject, condition, child = choices.get(race, (race, exclusions.get(race, ''), False))
        empty = '{ 1 = empty }'
        lists = {s: " ".join(f"1 = fu_card_{r}_{x}_{n}" for r, x, n in pictures if r == race and x == s) for s in "mf"}
        genes.append(f"""		fu_{race} = {{
			index = {i + 1}
			male = {{ {lists['m']} }}
			female = {{ {lists['f']} }}
			boy = {'male' if child else empty}
			girl = {'female' if child else empty}
			adolescent_boy = male
			adolescent_girl = female
			infant = {'male' if child else empty}
		}}
""")
        modifiers.append(f"""	fu_{race} = {{
		dna_modifiers = {{ accessory = {{ mode = add gene = fu_card template = fu_{race} range = {{ 0 1 }} }} }}
		weight = {{ base = 0 modifier = {{ add = 1000 {race_test(subject)}{condition} }} }}
	}}
""")
    write("in_game/common/genes/fu_genes_card.txt", """special_genes = {
accessory_genes = {
	fu_card = {
		inheritable = no
		fu_none = {
			index = 0
			male = { 1 = empty }
			female = male
			boy = male
			girl = male
			adolescent_boy = male
			adolescent_girl = male
			infant = male
		}
""" + "".join(genes) + "	}\n}\n}\n")
    write("main_menu/gfx/portraits/portrait_modifiers/zz_fu_cards.txt", """fu_card = {
	usage = game
	selection_behavior = weighted_random
	fallback = fu_none
	priority = 1
	fu_none = {
		dna_modifiers = { accessory = { mode = add gene = fu_card template = fu_none range = { 0 1 } } }
		weight = { base = 1 }
	}
""" + "".join(modifiers) + "}\n")


def stacks(pictures, layered, exclusions):
    """One gene and one group of modifiers for each layer, so that every layer is drawn by lot on its own."""
    genes, groups = [], []
    for layer in LAYERS:
        races = [race for race in layered if layer in layered[race]]
        role = LAYERS[layer].get('role', '')
        empty = "boy = { 1 = empty } girl = { 1 = empty } infant = { 1 = empty }"
        templates = f"		fu_none = {{ index = 0 male = {{ 1 = empty }} female = male adolescent_boy = male adolescent_girl = male {empty} }}\n"
        chosen = ""
        for i, race in enumerate(races):
            lists = {s: " ".join(f"1 = fu_card_{g}_{x}_{n}" for g, x, n in pictures if g == layered[race][layer] and x == s) or "1 = empty" for s in "mf"}
            templates += (f"		fu_{race} = {{ index = {i + 1} male = {{ {lists['m']} }} female = {{ {lists['f']} }} "
                          f"adolescent_boy = male adolescent_girl = female {empty} }}\n")
            chosen += f"""	fu_{race} = {{
		dna_modifiers = {{ accessory = {{ mode = add gene = fu_layer_{layer} template = fu_{race} range = {{ 0 1 }} }} }}
		weight = {{ base = 0 modifier = {{ add = 1000 {race_test(race)}{exclusions.get(race, '')} {role} }} }}
	}}
"""
        genes.append(f"	fu_layer_{layer} = {{\n		inheritable = no\n{templates}	}}\n")
        groups.append(f"""fu_layer_{layer} = {{
	usage = game
	selection_behavior = weighted_random
	fallback = fu_none
	priority = 1
	fu_none = {{
		dna_modifiers = {{ accessory = {{ mode = add gene = fu_layer_{layer} template = fu_none range = {{ 0 1 }} }} }}
		weight = {{ base = 1 }}
	}}
{chosen}}}
""")
    write("in_game/common/genes/fu_genes_layers.txt", "special_genes = {\naccessory_genes = {\n" + "".join(genes) + "}\n}\n")
    write("main_menu/gfx/portraits/portrait_modifiers/zz_fu_layers.txt", "".join(groups))


CAMERAS = ["camera_torso", "camera_body", "camera_torso_right_further_out"]


def gallery(people, filters=None):
    """Sample characters in global variables, and a window over the map that shows them."""
    filters = filters or ['is_adult = yes'] * len(people)
    who = [f'is_alive = yes {filters[i]} is_female = {female} is_ruler = {ruler} {race_test(race)}'
           + "".join(f" NOT = {{ this = global_var:fu_p_{j} }}" for j in range(i) if people[j] == people[i])
           for i, (race, female, ruler, _) in enumerate(people)]
    picks = "".join(f"""		random_country = {{
			limit = {{ NOT = {{ has_global_variable = fu_p_{i} }} any_character = {{ {who[i]} }} }}
			random_character = {{
				limit = {{ {who[i]} }}
				set_global_variable = {{ name = fu_p_{i} value = this }}
				debug_log = "FU_PORTRAIT|{i}|{race}|[THIS.GetCharacter.GetNameWithNoTooltip]"
			}}
		}}
""" for i, (race, *_) in enumerate(people))
    write("in_game/common/on_action/fu_portraits.txt", "on_game_start = { on_actions = { fu_portraits_pick } }\n"
          "weather_monthly_pulse = { on_actions = { fu_portraits_pick } }\nfu_portraits_pick = {\n	effect = {\n" + picks + "	}\n}\n")
    cells = ""
    full = ("portrait_standard_full_body_center_button = {{ position = {{ {x} {y} }} size = {{ 150 200 }} "
            "mask = \"gfx/portraits/portrait_mask_full_gradient.dds\" portrait_texture = "
            "\"[Character.GetAnimatedPortrait( 'full_torso', '{camera}', 'idle', PdxGetWidgetScreenSize(PdxGuiWidget.Self) )]\" }}\n")
    for i, (race, female, ruler, kind) in enumerate(people):
        x = 10 + i * 156
        wide = 10 + len(people) * 156
        body = ("portrait_standard_full_body_center_button = { position = { 0 30 } size = { 150 225 } }\n"
                "portrait_standard_head_framed_button = { position = { 0 265 } }\n"
                "portrait_standard_head_button = { position = { 70 250 } }\n"
                + full.format(x=0, y=360, camera="camera_torso_right"))
        if i in (0, 4, 5):       # the other cameras of the game, in the free space on the right
            row = (0, 4, 5).index(i)
            side = CAMERAS[:(1590 - wide) // 155]
            body += "".join(full.format(x=wide - x + c * 155, y=30 + row * 205, camera=name) for c, name in enumerate(side))
        cells += f"""
			widget = {{
				position = {{ {x} 40 }}
				size = {{ 155 600 }}
				visible = "[GetGlobalVariable('fu_p_{i}').IsSet]"
				datacontext = "[GetGlobalVariable('fu_p_{i}').GetCharacter]"
				text_single = {{ raw_text = "{kind}: {race}{' ruler' if ruler == 'yes' else ''}" autoresize = yes }}
				{body}
			}}"""
    widget = f"""
		widget = {{
			name = "fu_portrait_gallery"
			position = {{ 10 90 }}
			size = {{ 1580 660 }}
			allow_outside = yes
			filter_mouse = all
			background = {{ texture = "gfx/interface/fu_portraits/backdrop.dds" }}{cells}
		}}
"""
    import fast_ticks
    rel = "in_game/gui/hud_topbar.gui"
    text = (GAME_DIR / rel).read_text(encoding="utf-8-sig")
    assert text.count(fast_ticks.ANCHOR) == 1, "hud_topbar.gui has changed"
    write(rel, text.replace(fast_ticks.ANCHOR, fast_ticks.ANCHOR + widget))


def main(folder, *, show_gallery=True, stress=False, without_art=(), test_beard=False, special_demo=False,
         window_check=False, trial=False):
    extras = {}
    if window_check:
        if not folder or stress or without_art or test_beard or special_demo:
            raise ValueError('Window check requires an unmodified pilot with --art')
        import window_check as windows
        covered = set(TABLE['whole'])
        for kit in TABLE['kits'].values():
            if kit['sex'] == 'm':
                covered.update(kit['heads'])
        extras = windows.files(MOD_DIR / 'fu_play', [race_test(r) for r in sorted(covered)])
        show_gallery = False
    if (stress or without_art or test_beard or special_demo) and not folder:
        raise ValueError('Load and fallback tests require --art')
    if stress and (without_art or test_beard or special_demo or TABLE['special']):
        raise ValueError('Load test needs the full pilot')
    table = pilot(TABLE, without_art) if folder else TABLE
    hair = []
    if trial:
        if not folder or stress or without_art or test_beard or special_demo or window_check:
            raise ValueError('Trial needs --art with no other pilot experiments')
        from trial import probe
        table, prepared, hair = probe(folder, TABLE)
    validate(table, folder)
    demo = table['special_demo'] if special_demo else None
    if demo and (demo not in table['whole'] or demo in table['special']):
        raise ValueError('Special demo requires a whole pilot without overrides')
    if OUT.exists():
        if not (OUT / ".metadata/metadata.json").exists():
            raise SystemExit(f"{OUT} is not a build of this script")
        shutil.rmtree(OUT)
    write(".metadata/metadata.json", """{
	"name": "fu_portraits",
	"id": "fantasia_universalis.fu_portraits",
	"version": "0.0.1",
	"supported_game_version": "1.4.*",
	"short_description": "Trial of 2D portraits",
	"tags": ["Overhaul"],
	"relationships": [],
	"game_custom_data": {}
}""", bom=False)
    pictures, whole, layered = [], [], {}
    special = dict(table['special']) if folder else {}

    def add(group, sex, n, im, mask=None):
        pictures.append((group, sex, n))
        save_dds(im, OUT / FOLDER / f"{group}_{sex}_{n}.dds")
        if group.endswith("-skin"):
            save_dds(mask or Image.new("RGB", (16, 16), "white"), OUT / FOLDER / f"{group}_{sex}_{n}_mask.dds")
    if folder:
        whole = list(table['whole'])
        for race, name in table['whole'].items():
            im = cut_art.picture(*cut_art.load(folder / f"{name}.png"))
            for sex in "mf":
                add(race, sex, 0, im)
            if race == demo:
                special[race] = special_cards.examples(im)
        for race, variants in special.items():
            for kind, source in variants.items():
                im = source if race == demo else cut_art.picture(*cut_art.load(folder / f'{source}.png'))
                for sex in 'mf':
                    add(f'{race}_special_{kind}', sex, 0, im)
        for kit in table['kits'].values():
            heads, coats = prepared if trial else cut_art.cut(folder, kit)
            groups = {kind: f"{kit['coat_group']}-{kind}" for kind in coats}
            for kind, images in coats.items():
                for n, im in enumerate(images):
                    add(groups[kind], kit['sex'], n, im)
            for race, faces in heads.items():
                layered[race] = {"skin": f"{race}-skin", **groups}
                for n, (im, mask) in enumerate(faces):
                    add(f"{race}-skin", kit['sex'], n, im, mask)
                save_dds(cut_art.ramp(kit['heads'][race]['ramp']), OUT / FOLDER / f"{race}-skin_ramp.dds")
                for n, im in enumerate(hair):
                    group = layered[race]['hair'] = f'{race}-hair'
                    add(group, kit['sex'], n, im)
                for n, im in enumerate(cut_art.foregrounds(folder, kit['heads'][race], test_beard)):
                    group = layered[race]['face'] = f'{race}-face'
                    add(group, kit['sex'], n, im)
    else:
        samples = TABLE['placeholders']
        portrait, chart, race = samples['portrait'], samples['chart'], samples['layered']
        whole, layered = [portrait, chart], {race: {layer: f"{race}-{layer}" for layer in LAYERS}}
        for sex in "mf":
            for n in range(VARIANTS):
                add(portrait, sex, n, art.portrait(portrait, sex == "f", n))
            add(chart, sex, 0, art.calibration())
            for layer, images in art.layers(sex == "f").items():
                for n, im in enumerate(images):
                    add(f"{race}-{layer}", sex, n, im)
        save_dds(art.skin_ramp().convert("RGB").point(lambda v: v // 2), OUT / FOLDER / f"{race}-skin_ramp.dds")
    save_dds(Image.new("RGBA", (16, 16), (70, 62, 52, 255)), OUT / "main_menu/gfx/interface/fu_portraits/backdrop.dds")
    if stress:
        from load_test import expand
        expand(OUT / FOLDER, pictures)
    cutout = folder is not None and any('face' in layers for layers in layered.values())
    cards(pictures, whole, layered, special, cutout=cutout)
    for path, text in extras.items():
        write(path, text)
    if show_gallery and demo:
        gallery([(demo, 'no', 'no', 'child'), (demo, 'no', 'no', 'elder'), (demo, 'no', 'yes', 'crowned'),
                 (demo, 'no', 'no', 'base')], ['age_in_years < 16', 'age_in_years >= 60',
                                               'age_in_years >= 16 age_in_years < 60', 'age_in_years >= 16 age_in_years < 60'])
    elif show_gallery:
        gallery((table if folder else table['placeholders'])['gallery'])
    print(OUT, sum(1 for f in OUT.rglob("*") if f.is_file()), "files")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--art", type=Path)
    p.add_argument('--trial', action='store_true', help='Use raw P2 orc layers from --art instead of the pilot')
    p.add_argument('--no-gallery', action='store_true', help='Leave the game HUD alone for real-window tests')
    p.add_argument('--window-check', action='store_true', help='Disposable seven-day game with expedition event and no gallery')
    p.add_argument('--stress', action='store_true', help='Build 438 pictures and 272 masks from pilot art without the gallery')
    p.add_argument('--without-art', nargs='+', default=[], metavar='RACE', help='Keep these gallery subjects on vanilla 3D')
    p.add_argument('--test-beard', action='store_true', help='Hang a copper beard over each pilot coat')
    p.add_argument('--special-demo', action='store_true', help='Show child, elder, ruler and regular whole-card examples')
    args = p.parse_args()
    main(args.art, show_gallery=not (args.no_gallery or args.stress), stress=args.stress,
         without_art=args.without_art, test_beard=args.test_beard, special_demo=args.special_demo,
         window_check=args.window_check, trial=args.trial)
