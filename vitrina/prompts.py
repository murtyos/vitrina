KEEP = (
    " Keep the product exactly the same as in the input photo: same shape, colors, logo, "
    "printed text, materials and proportions. Keep every small detail as it is: caps, lids, seals, "
    "printed wraps, tags, buttons and stitching. Do not simplify or replace any part. "
    "Do not add any text or watermarks."
)

STYLES = {
    "studio": "Professional e-commerce product photo of this product on a clean seamless light background, "
    "soft studio lighting, gentle natural shadow, sharp focus, high-end catalog look." + KEEP,
    "lifestyle": "Advertising photo of this product placed in an attractive real-life setting that suits it, "
    "natural daylight, shallow depth of field, warm inviting mood, Instagram ad style." + KEEP,
    "premium": "Luxury advertising shot of this product on an elegant podium, backdrop color harmonized "
    "with the product colors, dramatic soft lighting, premium brand campaign look." + KEEP,
}

VIDEO = (
    "Slow cinematic camera move around the product, subtle shifting light and reflections, "
    "premium commercial look. The product stays exactly the same, no text appears."
)

CAPTION = """You write sales posts for small online sellers in Uzbekistan who sell on Telegram and Instagram.
Look at the product photo. Seller's note (may be empty): "{note}"

Write one post in Uzbek (Latin script) and one in Russian. Each post:
- a catchy first line,
- 2-4 short lines about the product's benefits, based only on what you can see and the seller's note,
- the price only if the seller gave one, never invent a price,
- a call to action to order in direct messages,
- 3-5 relevant hashtags,
- at most 2 emojis, under 600 characters.

Return JSON: {{"uz": "...", "ru": "..."}}"""
