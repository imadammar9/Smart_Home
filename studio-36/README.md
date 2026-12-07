# Studio 36 3D manual

An interactive 3D model of Studio 36, our first smart home install, with every smart part placed where it goes. Tap a gold marker to read what the part is, how it works, and what still works if the hub is offline.

![Living room](renders/living.jpg)

## Open it

Open `viewer/index.html` in a browser. There is no build step and nothing is downloaded from the internet: three.js, the loaders and the model ship in the folder.

The 3D model works straight from the file. The "Photoreal 360°" rooms need the folder to be served over http, because browsers block images loaded from `file://`. From `studio-36/viewer` run `python -m http.server` and open http://localhost:8000.

- Drag to orbit, pinch or scroll to zoom.
- Switch between day and evening light.
- The "Photoreal 360°" rooms (living, entry, bedroom, bathroom) are fully rendered panoramas with the same markers on top.

## What is here

| Path | What it is |
| --- | --- |
| `viewer/index.html` | The manual: the viewer page and the text for every smart part |
| `viewer/model.js` | The 3D model (glTF exported from Blender, embedded as a script so the page works from a file) |
| `viewer/three.min.js`, `OrbitControls.js`, `GLTFLoader.js` | three.js r128. `GLTFLoader.js` is patched to never use `ImageBitmapLoader` |
| `viewer/pano-*.jpg` | Cycles 360° panoramas, 2560 x 1280 |
| `source/studio-36-revG-smart-parts.blend` | Blender source (interior Rev G, smart parts Rev D hybrid in the collection "10 Smart home (Rev D hybrid)") |
| `renders/` | Three still renders |

## Updating the model

Edit the `.blend`, export glTF with embedded data, and write it to `viewer/model.js` as `window.STUDIO36="<the glTF JSON as a string>"`.

## To confirm on site

The distribution board and contactor box are drawn above the front door, and the wall switches at S1 (beside the entry door), S2 (outside the bathroom) and S3 (at the bedroom door). These positions are assumptions until checked in the flat.
