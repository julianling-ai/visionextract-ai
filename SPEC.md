# VisionExtract AI | Delivery specification

Independent portfolio exercise inspired by a [public image inventory brief](https://www.upwork.com/jobs/Image-Recognition-and-Inventory-Agent_~022126614404754199421/). No client relationship is implied. Use English for all source comments, UI text, documentation and portfolio materials.

## 1. Goal and constraints

Within one weekend, show a prospective client how to turn an image into structured data in under a minute. Make the same workflow reproducible on a clean machine.

- Target 6–8 hours including handover, with a hard limit of 10 hours.
- Limit total provider spending to USD 1 including retries, development, evaluation and recording. No hosting or other new costs.
- Prioritize the API over presentation. Cut decorative work, extra samples and supplementary analysis first. Stop at either limit and identify unmet criteria. Never substitute mock results for live acceptance.

## 2. Contract

- Run FastAPI locally. Send one JPEG or PNG in the multipart field named `file` to `POST /analyze`. Use the official OpenAI Python SDK with LLM_BASE_URL, LLM_API_KEY and VLM_MODEL. Include requirements.txt and .env.example.
- Return HTTP 200 with only an objects array. Each item contains a single nonempty English name. Prefer common category names and list each category once. A valid scene without objects yields an empty array.
- Example: one laptop and two chairs should yield laptop and chair, in either order. Score omissions and extra predictions separately from schema compliance.
- Serve interactive Swagger UI at /docs and publish the upload, response and error contracts at /openapi.json.
- Use authorized, non-sensitive samples and one vision model. Reject images above 10 MiB or 20 million pixels. Verify the actual encoding and decode the image.

## 3. Reliability, cost and data handling

Validate output with Pydantic. Use stable error codes and concise messages. Never include provider payloads, stack traces or keys. Keep keys on the server and out of version control. Do not retain uploads by default. Disclose third-party inference before submission and in the README.

Allow at most one retry across the SDK and application for transient connectivity, rate limits and temporary upstream failures. Target a 45-second processing deadline. Do not retry invalid inputs or authentication failures. Report model, elapsed time and known provider charges separately from the JSON. Report incomplete costs as N/A.

Use mocks for development. Verify pricing and credit balance before live calls, check spending in small batches and pause if the remaining budget is uncertain.

## 4. Delivery stages

| Stage | Hours | Acceptance |
| --- | ---: | --- |
| 1. Core API | 2 | Successful real JPEG and PNG uploads with documented response structure and interactive API docs |
| 2. Reliability | 1.5 | Offline checks cover the error matrix, timing and costs without credentials |
| 3. Demo | 1.5 | One static desktop page supports browse, drop, preview, analysis, highlighted JSON, copy, loading, errors and request metadata |
| 4. Evaluation | 1.5 | Ten labeled samples, repeatable scoring, original predictions, accounting and failure notes |
| 5. Handover | 1.5 | Clean installation and upload, English documentation, three screenshots and a 45–60 second demo |

Reserve at most two additional hours for acceptance fixes and handover.

## 5. Acceptance matrix

| Case | Expected outcome |
| --- | --- |
| Valid JPEG and PNG | Real and offline runs return the agreed schema |
| No objects or repeated categories | Empty list or distinct names |
| Missing, empty or corrupt input | 422 before inference |
| Unsupported image disguised as JPEG | 415 before inference |
| Byte or pixel limit exceeded | 413 before inference |
| Invalid JSON, missing fields or blank names | 502 with invalid output code |
| Upstream authentication, persistent throttling or timeout | 502, 503 or 504 respectively, bounded attempts and sanitized errors |
| Transient failure followed by success | Valid response with total elapsed time |
| Unknown charge | N/A without breaking the result |
| Valid upload after an error | Service recovers and the UI clears stale output |

Keep live calls separate from default pytest runs.

## 6. Evaluation protocol

Freeze the image list, expected main categories and English aliases before inference. Use two desk, two living room, two kitchen, two mixed, one occlusion and one low-light scene. Preserve the first run and write any repeat to a new path. Record image, UTC date, model, prompt version, output categories, errors, attempts, latency and cost.

Normalize and deduplicate within each image before matching. Aggregate matches and counts across images. Failed requests count as empty predictions with their original references intact.

- Schema success = valid responses / 10.
- Precision = matches / all predicted categories. Recall = matches / all reference categories.
- Mean latency includes failed calls and retry waits.
- Mean cost includes paid retries. Report coverage and mark missing totals or zero denominators as N/A.

Document one or two failures, or the hardest case if all pass. Do not retune labels after the run, guarantee accuracy or generalize to production photos.

## 7. Handover and stop rule

Prepare a publishable, independent Git repository with no secrets or private data. Include installation, configuration, startup, Swagger, HTTP examples, data handling, errors, limitations, tests, evaluation and reusable samples. Verify startup and an actual upload in a clean environment. Allow model changes through configuration alone.

Provide screenshots of the result page, Swagger response and evaluation summary. Demonstrate upload, copying JSON and API use in English. Enable the owner to explain data flow, credential handling, validation, failure modes, costs and evaluation.

Stop adding features after acceptance. Publication, proposals and client contact are separate decisions.

## 8. Out of scope

- Counts, prices, brands, colors, materials, localization, bounding boxes, segmentation and video.
- Batch upload, PDF/OCR, custom schemas, CSV or spreadsheet exports.
- Model comparison, training, fine-tuning, retrieval, agents and evaluation dashboards.
- Authentication, persistent history, databases, subscriptions and billing.
- React, Next.js, separate frontend builds, localization and dedicated mobile layouts.
- Containers, queues, concurrency tuning, cloud hosting and domains.

Revisit scope only for an explicit client request, repeated independent demand or concrete proposal feedback. Record evidence, effort and acceptance criteria first.
