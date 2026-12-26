# Building the pictures

    pip install fonttools brotli uharfbuzz pillow
    python build/build.py        # writes assets/*.svg

`img/` was cut once from the portfolio's own material with `prep.py` (needs numpy, scipy and imageio-ffmpeg) and `dots.js` (needs world-atlas, topojson-client and d3-geo). The fonts in `fonts/` are all under the SIL Open Font License.
