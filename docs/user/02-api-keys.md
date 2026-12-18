# 2. API keys

You need two keys. You can use one key for both if you prefer (see *Option B* at the end), but two
separate keys are the easiest to get right.

## Key 1: Google Maps key (photos of your house)

1. Open the [Google Cloud Console](https://console.cloud.google.com/) and sign in.
2. At the top, click the project picker → **New project**. Name it, for example, `home-assistant`,
   and create it.
3. Enable billing: ☰ menu → **Billing** → link a billing account to the project. Google Maps
   Platform requires this even when you stay within the free monthly usage.
4. Enable the three APIs. Go to ☰ → **APIs & Services → Library**, search for each of these and
   click **Enable**:
   - **Maps Static API**
   - **Street View Static API**
   - **Geocoding API**
5. Create the key: **APIs & Services → Credentials → Create credentials → API key**. Copy it.
6. Restrict the key (recommended). Click the key and set:
   - **API restrictions → Restrict key**, then tick the three APIs above.
   - Leave **Application restrictions** at *None*. Home Assistant calls Google from your home IP
     address, which may change, so an IP restriction can break setup.
7. Save.

## Key 2: Gemini key (drawing and feature detection)

1. Open [Google AI Studio → API keys](https://aistudio.google.com/apikey).
2. Click **Create API key**. Choose the same Google Cloud project as above or a new one.
3. Make sure **billing is enabled** for that project. In AI Studio, the key's row shows the plan.
   Click *Set up billing* if it says *Free*. Image generation does not work on the free tier.
4. Copy the key.

You enter both keys in the first setup step ([chapter 4](04-setup.md)):

| Field | Value |
|---|---|
| Google Maps API key | Key 1 |
| Image generator | Google Gemini |
| Image generator API key | Key 2 |
| Model | Leave blank (uses `gemini-3-pro-image`) |

## Option B: one key for everything

If you leave **Image generator API key** blank, the Google Maps key is used for Gemini too. That
only works if you also do the following in the Maps key's project:

1. **APIs & Services → Library → Generative Language API → Enable.**
2. On the key, under **API restrictions**, also tick **Generative Language API**.

If you skip this, drawing fails with *"Gemini refused the API key (403)"*.

## Option C: OpenAI

Choose **OpenAI** as the image generator and paste an OpenAI API key from
[platform.openai.com](https://platform.openai.com/api-keys). The default model is `gpt-image-1`.
OpenAI cannot do feature detection, so boxes and flows are not placed automatically. You can
still position them yourself ([chapter 8](08-customising.md)).

## Keeping keys safe

- The keys are stored in Home Assistant's config entry storage (`.storage/core.config_entries`),
  the same place as every other integration's credentials. They are never written to the scene
  files or sent to the browser.
- If a key leaks, delete it in the Cloud Console, create a new one and enter it with
  **Reconfigure**.

Next: [3. Installation and updates](03-installation.md)
