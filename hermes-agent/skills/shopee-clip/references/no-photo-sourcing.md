# No photo in the order — sourcing the product picture

The order came with no image and the Shopee short link is WAF-blocked (yoole-se-dryer 12-24). Record it with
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
5. A picture the ORDER brings later can be another brand's ad card for the same product type (a store's sister brand). Check the printed store/brand against the listing name; a match is usable as a ref, a mismatch goes to Fix.
   `clipjob.py photo <job> --use <file>`, then compare the printed `shape` with the ordered product; wrong object = another
   candidate. Never attach an unread image: Flow copies whatever the chip shows.
