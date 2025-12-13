import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from app.utils.logger import get_logger

logger = get_logger("generator")

class Generator:
    def __init__(self, model_path: str):
        if not model_path:
            raise ValueError("LOCAL_LLM_PATH not set")

        logger.info(f"[Generator] Loading model from: {model_path}")

        # Force CPU device
        device = "cpu"

        # Load tokenizer (fast=True avoided to prevent missing libs offline)
        tokenizer = AutoTokenizer.from_pretrained(model_path)

        # ---- MOST IMPORTANT FIX ----
        # Do NOT use device_map, do NOT use low_cpu_mem_usage
        # Load model fully on CPU
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float32,     # always CPU-safe dtype
            local_files_only=True          # offline
        )

        # Build text-generation pipeline
        self.pipe = pipeline(
            "text-generation",
            model=model,
            tokenizer=tokenizer,
            device=-1,                      # -1 = CPU
            max_new_tokens=512,
            temperature=0.3,
            do_sample=True
        )

    def generate(self, prompt: str) -> str:
        logger.info("[Generator] Generating response...")
        try:
            out = self.pipe(prompt)[0]["generated_text"]
            # Strip the prompt from the output
            return out[len(prompt):].strip()
        except Exception as e:
            logger.error(f"[Generator] Error: {e}")
            return "Error generating text."

