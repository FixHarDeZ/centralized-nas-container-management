# No photo in the order — sourcing the product picture

Only for an order without any image: one he attached is the product, `--none` is refused. The Shopee short link is WAF-blocked (yoole-se-dryer 12-24). Record it with
`clipjob.py photo <job> --none "<why>"`, then look for the picture yourself; ask Fix only when this ladder ends empty.
Stop at the first source that shows the EXACT ordered product.

1. **shopid / itemid without opening Shopee.** `curl -sL 'https://r.jina.ai/<shopee short link>'`: the `Final URL` line carries
   `/<shopid>/<itemid>`. A `403` after a success is throttling at the target: one try per URL, never a loop. Else Google Images
   for the exact listing title: the shopping tiles carry `data-offer-id` (itemid) and `data-merchant-id` (shopid).
2. **Item JSON through the reader** (the direct API answers 403):
   `curl -sL 'https://r.jina.ai/https://shopee.co.th/api/v4/item/get?itemid=<id>&shopid=<id>'` → `data.name`, `data.price`,
   `data.images[]`, image ids in `data.rich_text_description`. Name and price must match the order.
3. **Download, no auth:** `https://down-th.img.susercontent.com/file/<image_id>` (browser User-Agent). Gallery `images[]` first.
4. **Read every candidate before attaching it** (0 vision budget):
   `uv run --with "opencv-python-headless<5" --with numpy --with pillow python S/shaperead.py ref <file>`. A listing also holds
   other products, infographics and lifestyle scenes; an infographic panel is no ref. Prefer a plain packshot to an ad card.
   Both Shopee endpoints often answer 403 or an empty shell through the reader; when they do, the ladder is over: go to the
   one question below, not to more URLs.
5. **No listing photo anywhere, but the brand's official video shows the exact model:** pull one frame of the product
   (`ffmpeg -ss <t> -i trailer.mp4 -frames:v 1 f.jpg`, pick a moment with no supers or people covering it), then
   `clipjob.py photo <job> --use <f.jpg>`. The verdict comes back `card` (a video frame reads like an ad card): that is
   expected; the 📎 line on the board says the ref is a video frame. Fix must approve the board knowing this before it goes out.
   A `photo --none` already written does not block the later `--use`.
   **A video frame can show another colourway than the order** (a model's bag in a different colour, or a shot from another SKU). Before `--use`, read the frame's colour, flap and strap against the ordered product; a mismatch is a wrong frame, so pull one from another moment. A corrected picture from Fix replaces the ref: re-run `photo --use`, `photo --shape`, edit the shot spec, `shots`, then `pack <job> --shot K --ref <ref1.jpg>` (a plain `pack` refuses an already packed shot).
   **`new` refuses without a reference picture** ("no reference picture"), so a job with no listing photo needs step 5 before `new`, not after.
   **Settle the colourway before the board, not after the pack.** A video frame is the only ref available when the listing is empty, so its colours (body, flap, straps, tags) are unverified until Fix sees them. Put the frame's colours on the board's 🔎 line and let Fix's approval cover them; a colour he rejects after the prompt is packed costs a re-pack and a new prompt message.
6. A picture Fix sends later IS the product, whatever name is printed on it: `clipjob.py photo <job> --use <file>` and go on (`command-gotchas.md` → His picture).
   A candidate YOU found is another matter: store and brand must match the listing name, and the printed `shape` the ordered product; wrong object =
   another candidate. Never attach an unread image: Flow copies whatever the chip shows.
