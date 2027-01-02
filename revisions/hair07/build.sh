set -eu
src=${PBD_SRC:?Specify PositionBasedDynamics 2.2.2 source}
test "$(git -C "$src" rev-parse HEAD)" = f8bf0670f95d94cd3231fedc3777c193dc369e02
test -z "$(git -C "$src" status --porcelain)"
g++ -std=c++17 -O3 -DUSE_DOUBLE -DEIGEN_MPL2_ONLY -fPIC -shared -ffunction-sections \
  -Wl,--gc-sections,-z,defs -I"$src" -I"$src/extern/eigen" "$(dirname "$0")/rod.cpp" \
  "$src/PositionBasedDynamics/XPBD.cpp" "$src/PositionBasedDynamics/MathFunctions.cpp" "$src/PositionBasedDynamics/PositionBasedDynamics.cpp" \
  -o "${HAIR_LIB:?Specify private output shared library}"
