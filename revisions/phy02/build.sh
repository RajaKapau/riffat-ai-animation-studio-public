set -eu
cd "$(dirname "$0")"
src="${PBD_SRC:?set PBD_SRC}"
test "$(git -C "$src" rev-parse HEAD)" = f8bf0670f95d94cd3231fedc3777c193dc369e02
test -z "$(git -C "$src" status --porcelain)"
g++ -std=c++17 -O2 -DUSE_DOUBLE -DEIGEN_MPL2_ONLY -fPIC -shared -ffunction-sections -Wl,--gc-sections,-z,defs \
    -I"$src" -I"$src/extern/eigen" project.cpp "$src/PositionBasedDynamics/XPBD.cpp" \
    "$src/PositionBasedDynamics/MathFunctions.cpp" "$src/PositionBasedDynamics/PositionBasedDynamics.cpp" -o "${PHY_LIB:?set PHY_LIB}"
