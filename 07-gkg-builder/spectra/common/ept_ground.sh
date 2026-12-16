#!/bin/bash
# ept_ground.sh XMIN YMIN SIZE OUTDIR : ground model (mean elevation of class 2 returns per 1 m cell) for one square of
# the USGS 3DEP EPT CA_SanFrancisco_1_B23, in EPSG:26910 meters at 1 m. Same reader, bounds and grid as ept_tile.sh
# (job 426), so the ground and surface models align cell for cell.
x0=$1; y0=$2; s=$3; o=$4; n=ground_${x0}_${y0}
[ -s "$o/$n.tif" ] && exit 0
b=$(~/geometis-venv/bin/python -I -c "
from pyproj import Transformer; t=Transformer.from_crs(26910,3857,always_xy=True)
xs,ys=zip(*[t.transform(x,y) for x in ($x0-20,$x0+$s+20) for y in ($y0-20,$y0+$s+20)]); print(f'([{min(xs)},{max(xs)}],[{min(ys)},{max(ys)}])')")
cat > "$o/$n.json" <<J
[ {"type":"readers.ept","filename":"https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CA_SanFrancisco_1_B23/ept.json","bounds":"$b","threads":4},
  {"type":"filters.range","limits":"Classification[2:2]"},
  {"type":"filters.reprojection","in_srs":"EPSG:3857","out_srs":"EPSG:26910"},
  {"type":"writers.gdal","filename":"$o/$n.tif","resolution":1.0,"output_type":"mean","data_type":"float32",
   "origin_x":$x0,"origin_y":$y0,"width":$s,"height":$s,"nodata":-9999,"gdalopts":"COMPRESS=DEFLATE,TILED=YES"} ]
J
pdal pipeline "$o/$n.json" || { echo "PDAL FAILED $n"; rm -f "$o/$n.tif"; }
