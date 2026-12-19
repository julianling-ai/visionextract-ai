# Photo evaluation

On 19 December 2026, the local FastAPI handler processed ten [photographs from Wikimedia Commons](../../samples/photos/README.md) with `openai/gpt-6-luna` and prompt 1.0. Each [first response](first.jsonl) took one provider attempt. Later walkthrough calls are separate.

## What counts as a match?

The [reference list](ground_truth.json) includes the main identifiable objects in each photo. Count a category at most once in an image. A table visible as a piece of furniture counts. A cropped supporting surface behind stationery does not. Count the physical monitor in photo 01 and exclude the bicycle pictured on it. For the breakfast scene the references include solid food and containers, leaving out the liquids. For the supermarket scene they describe packaging types, shelving and price tags. The list is a human judgment about prominence and scope. Some other visible details are reasonable predictions too.

After trimming and case folding, apply the fixed synonym map to both lists and remove duplicates. For instance, `smartphone` maps to `phone`. Match the two sets in each image and sum their sizes and intersection sizes across images. A failed call contributes all its references and zero predictions. The scoring aliases never change the API output.

## First-run counts

| Photo | Matches | Predictions | References | Time (ms) |
| --- | ---: | ---: | ---: | ---: |
| [01 · Workstation](../../samples/photos/01-workstation.jpg) | 10 | 15 | 11 | 4,857 |
| [02 · Laptop](../../samples/photos/02-laptop.jpg) | 4 | 5 | 4 | 3,212 |
| [03 · Living room](../../samples/photos/03-living-room.jpg) | 9 | 14 | 12 | 4,822 |
| [04 · Apartment](../../samples/photos/04-apartment.jpg) | 11 | 17 | 14 | 3,779 |
| [05 · Kitchen](../../samples/photos/05-kitchen.jpg) | 11 | 13 | 14 | 4,770 |
| [06 · Breakfast](../../samples/photos/06-breakfast.jpg) | 14 | 16 | 14 | 4,315 |
| [07 · Supermarket](../../samples/photos/07-supermarket.jpg) | 3 | 4 | 6 | 4,179 |
| [08 · Clutter](../../samples/photos/08-clutter.jpg) | 8 | 13 | 11 | 6,580 |
| [09 · Occlusion](../../samples/photos/09-occlusion.jpg) | 7 | 8 | 10 | 5,976 |
| [10 · Low light](../../samples/photos/10-low-light.jpg) | 9 | 11 | 9 | 4,355 |
| **Total** | **86** | **116** | **105** | **46,845** |

Precision was 86/116 (74.1%) and recall was 86/105 (81.9%). The model produced 30 unmatched categories and missed 19 reference categories. All 10 responses passed schema validation. Mean server latency was 4,684.5 ms. The reported total cost was USD 0.0019871, or USD 0.00019871 per photo.

## How to interpret the misses

- **Wrong object.** In photo 04, a cat is barely visible along the lower edge. The source photographer identifies the cat in the [original caption](https://www.flickr.com/photos/milkyfactory/17199963905/). The model returned `dog`. This counts as one extra label and one missed reference.
- **Occlusion.** Several tools overlap in photo 09. The model returned `corkscrew` and missed the knife, ladle and pastry blender. The [source description](https://commons.wikimedia.org/wiki/File:Kitchen_utensils-01.jpg) identifies the tools.
- **Vocabulary.** In photo 01 the model returned `media player` for a reference named `music player`. The frozen alias table has no such mapping. That near match still counts as a miss and an extra. In photo 05, `spray bottle` and `bottle` collapse to a single scored category.

These ten deliberately selected scenes show how the contract and scoring work. They are too few to estimate performance on a customer's inventory. For an inventory pilot, agree on category names, background exclusions and which mistakes require review before scoring a representative sample.

## Reproduce without a provider key

From the repository root, run the commands below. The checksums cover the ten JPEGs and the label file as frozen before inference. The offline test suite also checks them.

```sh
shasum -a 256 -c evaluation/photos/SHA256SUMS
python -m evaluation.evaluate evaluation/photos/first.jsonl --dataset photos
```
