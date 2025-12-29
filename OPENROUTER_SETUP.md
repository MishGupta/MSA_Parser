# OpenRouter Setup Guide

## What is OpenRouter?

OpenRouter is a unified API gateway that provides access to multiple LLM models through a **single API key**. This is perfect for testing multiple models!

**Benefits:**
- ✅ One API key for all models
- ✅ No need for separate accounts
- ✅ Easy to switch between models
- ✅ Competitive pricing
- ✅ Access to DeepSeek, Qwen, Mistral, and many more

---

## Setup Steps

### 1. Get OpenRouter API Key

1. Go to https://openrouter.ai/
2. Sign up / Log in
3. Go to **Keys** section
4. Create a new API key
5. Copy the key (starts with `sk-or-...`)

### 2. Add to .env File

Add this line to your `.env` file:

```env
OPENROUTER_API_KEY=sk-or-your-actual-key-here
```

**That's it!** One key for all models.

---

## How It Works

The script will automatically:
1. Check if `OPENROUTER_API_KEY` is set
2. If yes → Use OpenRouter for all supported models
3. If no → Fall back to direct API keys

### Models Available via OpenRouter:

- ✅ **DeepSeek-V3.2** → `deepseek/deepseek-chat`
- ✅ **DeepSeek-V2-7B** → `deepseek/deepseek-v2`
- ✅ **Qwen-2.5-7B** → `qwen/qwen-2.5-7b-instruct`
- ✅ **Mistral-7B** → `mistralai/mistral-7b-instruct`

**And many more!** Check https://openrouter.ai/models for full list.

---

## Cost Comparison

### OpenRouter Pricing:
- Pay per use (no upfront costs)
- Competitive rates
- One billing account for all models
- See pricing at https://openrouter.ai/models

### Benefits:
- No need to recharge multiple accounts
- Unified billing
- Easy to track costs

---

## Testing with OpenRouter

Once you add `OPENROUTER_API_KEY` to your `.env` file:

```bash
python3 test_models.py --pdf Test_MSA_Document.pdf --api
```

The script will:
1. Detect OpenRouter key
2. Use OpenRouter for DeepSeek models (and others if configured)
3. Test all models with one key!

---

## Model Names in OpenRouter

The script uses these OpenRouter model names:

| Model | OpenRouter Name |
|-------|----------------|
| DeepSeek-V3.2 | `deepseek/deepseek-chat` |
| DeepSeek-V2-7B | `deepseek/deepseek-v2` |
| Qwen-2.5-7B | `qwen/qwen-2.5-7b-instruct` |
| Mistral-7B | `mistralai/mistral-7b-instruct` |

**Note:** Model names may change. Check https://openrouter.ai/models for current names.

---

## Troubleshooting

### Error: "OpenRouter model name not configured"
- The model name in OpenRouter might be different
- Check https://openrouter.ai/models for correct name
- Update the model configuration in `test_models.py`

### Error: "401 Unauthorized"
- Check your OpenRouter API key is correct
- Make sure it starts with `sk-or-`
- Verify key is active at https://openrouter.ai/keys

### Error: "402 Payment Required"
- Add credits to your OpenRouter account
- Go to https://openrouter.ai/credits

---

## Advantages of OpenRouter

1. **One Key, Many Models** - No need for multiple API keys
2. **Easy Testing** - Switch models easily
3. **Unified Billing** - One account for all
4. **No Recharge Hassle** - Pay as you go
5. **Access to Latest Models** - New models added regularly

---

## Next Steps

1. ✅ Get OpenRouter API key from https://openrouter.ai/
2. ✅ Add to `.env` file: `OPENROUTER_API_KEY=sk-or-...`
3. ✅ Run test: `python3 test_models.py --pdf Test_MSA_Document.pdf --api`
4. ✅ All models will use OpenRouter automatically!

**You only need ONE API key now!** 🎉

