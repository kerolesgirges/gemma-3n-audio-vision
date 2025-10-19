# Gemma 3N Audio/Vision Model Integration

This repository contains code for working with Google's Gemma 3N model, specifically focused on audio and vision processing capabilities.

## Features
- Multimodal input support (image, audio, text)
- Memory-efficient model loading
- Audio transcription and analysis
- Vision-based tasks

## Prerequisites
- Python 3.13+
- Hugging Face account with accepted Gemma model terms
- Access to the Gemma 3N model

## Setup
1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Set up your environment variables in `.env`:
```bash
HF_TOKEN=your_huggingface_token
```

## Usage
The main notebook `gemma-3n.ipynb` demonstrates:
- Text generation
- Image analysis
- Audio processing
- Video frame analysis

## Model Details
Using `google/gemma-3n-e4b-it`:
- Multimodal Transformer architecture
- Matryoshka parameter activation
- Conditional parameter loading
- 4-bit quantization support

## Configuration
See `.env.example` for required environment variables.

## License
This project uses the Gemma model which requires accepting Google's model terms.