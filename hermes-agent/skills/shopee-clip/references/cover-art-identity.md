# Printed artwork nobody can read — settle identity by COVER ART

Depth moved out of `product-image-prep.md` (that file hit the 100 K cap). Read when the product's identity IS
printed artwork and the lettering cannot be read reliably — the printed-title illegibility rule
(`house-rules.md`) still keeps that title out of VO and pills, but it does NOT force dropping the reference.

Three vision reads of one Switch case returned three different Square Enix titles: a stylised logo is drawn art, so
word-level reads disagree while the ARTWORK is unique and directly comparable.
1. Run `scripts/box_crop.py` for the candidates as usual, then tile those candidates AND the publisher's official key
   art side by side on ONE sheet (tile labels drawn in code), sized for the call.
2. ONE `vision_analyze`: MATCH / DIFFERENT per candidate against the official art, plus the whole-case and
   price/promo/UI/people verdicts — one check closes identity AND the photo gate together.
3. MATCH = the photo really shows the product the order names (note it and continue); no match = the listing photo
   is another title — build around what the order text leads with and name the dropped image in the delivery.

Getting the official art from a console storefront: FASTEST is one grep for `productImage({"shape":"square"})` in
the page HTML — that field's id IS the square key art (fallback when the field is missing: the page carries
SEVERAL `publicId`s for one nsuid and MOST are 16:9 screenshots, so among the hashes take the one referenced
WITHOUT an `ar_…` transform). Fetch at
`https://assets.nintendo.com/image/upload/w_1600/q_auto/f_auto/<publicId>` and ffprobe it BEFORE attaching:
~1:1 (1600×1600) = cover art; 16:9 (1600×900) = you grabbed a screenshot id — go back to the square field.
