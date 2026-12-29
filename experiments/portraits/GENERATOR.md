# P2 — a private Colab trial

Use [Stable Diffusion 1.5](https://huggingface.co/sd-legacy/stable-diffusion-v1-5) (CreativeML OpenRAIL-M)
and [Diffusers LoRA](https://huggingface.co/docs/diffusers/v0.35.1/en/training/lora). Review the model licence
and source permissions separately. Neither a mod licence nor local ownership implies permission to train or upload.
Keep sources, captions, checkpoints, results and notebook outputs private. Do not push to the Hub.

The base was tuned at 512 square. Use fp16 on a T4, one example at a time, checkpoint activations and train
only rank-4 attention adapters, not the text encoder or VAE. This leaves more room on a 15 GB GPU than the
4B proposal in [ART](ART.md): 4B parameters alone cost about 7.5 GiB at half precision, before other models,
activations and training state. The tradeoff is detail and prompt fidelity. Test small regions at 512 square
instead of shrinking a face to a fraction of a full figure. Upsampling is not new detail.

Use the same four-channel base for masked latent blending, not a second nine-channel checkpoint. This keeps
the LoRA on the model it was trained against. Always restore unselected source pixels afterwards. A GPU smoke
run and a visual comparison are still required; this is a memory budget, not a measured fit.
