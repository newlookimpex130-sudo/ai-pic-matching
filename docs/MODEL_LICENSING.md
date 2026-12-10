# Face model licensing — read before production

Face recognition code licences and model-weight licences are **separate**. An Apache/MIT repository can ship weights that are research-only. Never assume the code licence covers the weights.

## Providers in this repository

| Provider | Code | Weights | Status |
|---|---|---|---|
| `opencv` | OpenCV, Apache-2.0 | Bundled Haar cascade (Apache-2.0) | **Development / CI only.** Haar cascade detects faces; the "embedding" is a normalised image descriptor, not a biometric recognition model. `production_ready = false`. |
| `dlib` | dlib, Boost Software License 1.0 | `dlib_face_recognition_resnet_model_v1.dat` and `shape_predictor_68_face_landmarks.dat`, distributed by dlib under the Boost Software License | Commercially usable. Weights are **not bundled**; supply them yourself. |
| `mock` | This repository | None | Tests only. |

## Verification steps before using `dlib` commercially

1. Download weights only from the official dlib distribution page.
2. Read the licence text accompanying both model files and archive it with your deployment records.
3. Confirm the dataset/model licence independently of the source repository licence.
4. Record the model version and file checksums in your deployment configuration.
5. If your legal review rejects the weights, implement a different `FaceProvider` in `app/modules/recognition/` and set `FACE_PROVIDER` accordingly. The rest of the pipeline is provider-agnostic.

## Configuration

```env
FACE_PROVIDER=dlib
DLIB_MODEL_PATH=/models/dlib_face_recognition_resnet_model_v1.dat
DLIB_LANDMARKS_PATH=/models/shape_predictor_68_face_landmarks.dat
MATCH_THRESHOLD=0.60
```

`FACE_PROVIDER=auto` (default) uses dlib when both weight paths are configured and readable; otherwise it falls back to the OpenCV dev provider and logs `dev_provider_in_use`. Health check reports the active provider. There are no hardcoded accuracy claims.

## Privacy notes

- Embeddings are stored only for the duration of the scan and are deleted when processing finishes (maximum retention configured, default 60 minutes).
- No persistent biometric profiles are created.
- No embeddings, selfies or image bytes are written to logs.
- Match confidence is shown for manual review; every result can be dismissed.
