# Earth coastline source

Made with [Natural Earth, 1:50 million land](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/). The authors publish the map data in the [public domain](https://www.naturalearthdata.com/about/terms-of-use/).

The compressed [land polygons](ne_50m_land.geojson.gz) contain the unmodified [GeoJSON at version 5.1.2](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_land.geojson). The decompressed file has 1,636,166 bytes and SHA-256 `e874b27a51d146452be360cafb3cc50c86001074a67d534113e6534682f9826b`. The file is stored here so maps rebuild offline.

The [planet generator](../../tools/studio/terra.py) uses the polygon outlines to determine where land meets ocean. It generates the climate bands, terrain color, weather and coastal shading procedurally. These effects are illustrative and do not represent satellite or meteorological observations.
