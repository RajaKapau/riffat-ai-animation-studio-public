set -eu
export HOME="$PWD/profile" XDG_CONFIG_HOME="$PWD/profile/config" XDG_CACHE_HOME="$PWD/profile/cache" XDG_DATA_HOME="$PWD/profile/data"
B=("${BLENDER_LTS:-blender}" -b -t 2 --offline-mode)
if [[ $1 == install ]]; then
 mkdir "$HOME"
 for n in mmd_tools vrm; do
 "${B[@]}" --command extension install-file -r user_default -e "$PWD/assets/$n.zip"
 done
else
 for i in 1 2; do "${B[@]}" --python-exit-code 9 -P probe.py; done
fi
