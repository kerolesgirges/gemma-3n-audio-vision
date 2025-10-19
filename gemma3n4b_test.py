import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from pathlib import Path
from huggingface_hub import login
import timm  # Required for the model

def setup_model():
    # First, check for HF_TOKEN environment variable
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        print("⚠️ HF_TOKEN environment variable not found.")
        print("Please create an access token at: https://huggingface.co/settings/tokens")
        print("Make sure you're logged in with: koko.100010@gmail.com")
        raise RuntimeError("HF_TOKEN not found")

    model_id = "google/gemma-3n-E4B-it"
    cache_dir = Path.home() / ".cache" / "huggingface"
    
    # Ensure cache directory exists
    cache_dir.mkdir(parents=True, exist_ok=True)
    
    print("🔄 Loading tokenizer...")
    try:
        # Pass token directly to from_pretrained
        tokenizer = AutoTokenizer.from_pretrained(
            model_id,
            trust_remote_code=True,
            token=hf_token
        )
    except Exception as e:
        print(f"❌ Error loading tokenizer: {str(e)}")
        raise

    print("🔄 Loading model (this may take a few minutes)...")
    try:
        # Determine device
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🖥️ Using device: {device}")
        
        model = AutoModelForCausalLM.from_pretrained(
            model_id,
            trust_remote_code=True,
            token=hf_token,
            device_map=None,  # Don't use device map
            low_cpu_mem_usage=True,
            torch_dtype=torch.float32
        )
        model = model.to(device)
    except Exception as e:
        print(f"❌ Error loading model: {str(e)}")
        raise
        
    return tokenizer, model

def generate_response(tokenizer, model, prompt, max_tokens=200, temperature=0.6):
    try:
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            temperature=temperature,
            do_sample=True,
            top_k=50,
            top_p=0.95
        )
        return tokenizer.decode(outputs[0], skip_special_tokens=True)
    except Exception as e:
        print(f"❌ Error generating response: {str(e)}")
        raise

def main():
    try:
        # Setup model
        tokenizer, model = setup_model()
        
        # Test prompts
        prompts = [
            "Explain VLANs to a networking beginner in 5 short bullet points.",
            "Write a simple Python function to calculate the factorial of a number.",
            "What are the key differences between TCP and UDP protocols?"
        ]
        
        print("\n🚀 Generating responses...")
        for i, prompt in enumerate(prompts, 1):
            print(f"\n📝 Prompt {i}: {prompt}")
            print("-" * 50)
            response = generate_response(tokenizer, model, prompt)
            print(f"🤖 Response:\n{response}\n")
            
    except Exception as e:
        print(f"\n❌ An error occurred: {str(e)}")
    finally:
        # Clean up CUDA memory if needed
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

if __name__ == "__main__":
    main()
