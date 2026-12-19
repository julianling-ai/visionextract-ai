# VisionExtract AI

Turn a JPEG or PNG into a JSON list of distinct object categories. For example, a shelf full of drinks can yield one `bottle` entry. This independent portfolio project includes a local FastAPI endpoint, a browser demo and two reproducible evaluations.

[Watch the 55-second walkthrough](docs/demo.mp4) · [Swagger example](docs/swagger.png) · [Evaluation summary](docs/evaluation.png)

![A real supermarket shelf and the JSON categories returned by the API](docs/demo.png)

Supermarket photo by [David Villa](https://commons.wikimedia.org/wiki/File:Shelves_of_beverage_at_a_supermarket_in_Taipei_20061221.jpg), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). The [photo credits](samples/photos/README.md) cover all ten inputs and the walkthrough.

## Run locally

Use Python 3.11 or 3.12 on macOS or Linux. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Edit the local .env file before starting. For runtime only, install requirements.txt instead. Shell variables take precedence over the project file.

| Variable | Purpose |
| --- | --- |
| LLM_BASE_URL | Trusted OpenAI-compatible API root. The example uses OpenRouter. |
| LLM_API_KEY | Your server-side provider key. Never include it in a browser request or commit it. |
| VLM_MODEL | Vision model ID. The provider must support image data URLs and JSON object responses. Change the variable and restart to switch models. |

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the demo](http://127.0.0.1:8000/) and choose [the supermarket photo](samples/photos/07-supermarket.jpg) or any image in `samples/photos`. Click **Analyze image**, then **Copy JSON**. Selecting a file previews it locally. Analysis sends the original bytes, including any embedded metadata, to the configured API and its model provider. Remove sensitive metadata before uploading. Each analysis can incur charges.

The app does not intentionally retain uploads. Multipart handling can temporarily spool files to disk. Provider retention policies apply. Use a trusted endpoint and non-sensitive images you have permission to share. Keep the service on loopback. It has no user authentication, public rate limits or billing controls.

## API

Open [Swagger UI](http://127.0.0.1:8000/docs), expand **POST /analyze**, choose **Try it out**, select one file and press **Execute**. Swagger assets load from a CDN. The [OpenAPI schema](http://127.0.0.1:8000/openapi.json) is served locally.

```sh
curl -i -F 'file=@samples/photos/07-supermarket.jpg' http://127.0.0.1:8000/analyze
```

The first photo evaluation returned HTTP 200 with this body for that file.

```json
{"objects":[{"name":"shelf"},{"name":"bottle"},{"name":"box"},{"name":"snack bag"}]}
```

The walkthrough used a separate live call. It returned `bag` where the first run returned `snack bag`. Labels and order can vary across requests. The API removes identical names without regard to case. It can return synonyms or background objects. It provides no counts, bounding boxes or confidence scores.

The server inspects the file format, verifies and decodes it, then sends a base64 image and a fixed prompt through the OpenAI Python SDK. Pydantic checks the response structure. The API reports X-Model, X-Latency-Ms, X-Attempts and X-Cost-USD. Model falls back to the configured ID. Cost is N/A if unavailable or if a retry obscures total billing.

| HTTP | Meaning and action |
| --- | --- |
| 413 | Reduce the image to at most 10 MiB and 20 million pixels. |
| 415 | Convert the image to JPEG or PNG. |
| 422 | Send exactly one decodable image using the field named file. |
| 502 | Check provider credentials, model compatibility or invalid output. |
| 503 | Check missing configuration or wait for rate limits to clear. |
| 504 | The provider or processing deadline expired. Try again later. |

Example error: `{"code":"invalid_image","message":"Upload a complete, decodable image."}`

SDK retries are disabled. The app allows one retry for transient network failures or selected temporary HTTP errors. The 45-second processing deadline starts after multipart parsing. Upload time is outside this deadline. The latency header measures server time through response creation.

## Offline checks

Run these commands from the activated development environment. They require no provider credentials or paid requests.

```sh
python -m pytest -q
python -m evaluation.evaluate evaluation/photos/first.jsonl --dataset photos
python -m evaluation.evaluate evaluation/first.jsonl
```

## Evaluation

Both first runs used `openai/gpt-6-luna` with prompt 1.0 on December 19, 2026. The photos cover workspaces, living rooms, a kitchen, a breakfast table, a supermarket shelf, a cluttered desk, overlapping utensils and a dim room. The original illustrations remain available as a simpler baseline.

| Metric | 10 real photos | 10 illustrations |
| --- | ---: | ---: |
| Valid schema | 10/10 | 10/10 |
| Category precision | 86/116 (74.1%) | 28/36 (77.8%) |
| Category recall | 86/105 (81.9%) | 28/28 (100%) |
| Mean server latency | 4.6845 s | 4.342 s |
| Mean cost per image | USD 0.00019871 | N/A |
| Known charges | USD 0.0019871 across 10/10 | USD 0.0010282 across 9/10 |

The photo run matched 86 reference labels, missed 19 and returned 30 additional categories. In the [apartment](samples/photos/04-apartment.jpg), the model labeled a partially visible cat as a dog. In the [utensil rack](samples/photos/09-occlusion.jpg), it missed three overlapping tools. Some mismatches reflect label scope or wording. Schema validation alone cannot establish semantic accuracy.

Each set uses its own labels and alias list fixed before inference. After normalization, each category counts once per image. Precision divides total matches by total predictions. Recall divides total matches by total references. Failed requests count as empty predictions. The illustrated occlusion case needed two attempts, leaving its total cost unknown. The table excludes demo calls.

The two small sets have different objects, scene complexity and vocabulary. The numbers describe these samples only. They cannot isolate the effect of photographic realism or predict performance on another inventory.

- **Photos** · [Per-image scores and failure notes](evaluation/photos/README.md) · [Labels and aliases](evaluation/photos/ground_truth.json) · [First-run records](evaluation/photos/first.jsonl) · [Checksums](evaluation/photos/SHA256SUMS)
- **Illustrations** · [Original images](samples/images) · [Labels and aliases](evaluation/ground_truth.json) · [First-run records](evaluation/first.jsonl)

### Optional paid repeat

Check model prices, balance and data permissions first. Use a new filename for every run. Start with one photo.

```sh
python -m evaluation.evaluate evaluation/photos/repeat.jsonl --dataset photos --live --start 0 --count 1
```

Check spending and resume with the recorded sample count as the zero-based start index. For example, pass `--start 1 --count 4` after one recorded request. Use at most four images per batch and keep the same dataset and path. For illustrations, specify `--dataset illustrations` and a separate file. The runner stops a batch on unknown cost or an individual charge over USD 0.05. The check happens after billing. Never overwrite either first run. Keep total project spend below USD 1.

See [SPEC.md](SPEC.md) for acceptance criteria and scope.
