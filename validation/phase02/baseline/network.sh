base=https://download.blender.org/release/Blender4.5/blender-4.5.17
for url in "$base-linux-x64.tar.xz" "$base.sha256" https://download.blender.org/release/Blender4.5/ https://extensions.blender.org/add-ons/mmd-tools/ https://github.com/MMD-Blender/blender_mmd_tools/releases/tag/v4.5.14 https://github.com/saturday06/VRM-Addon-for-Blender/releases/tag/v4.10.5; do
echo "$url"
curl -sSLI --max-time 15 "$url" | grep -Ei '^HTTP|^content-length|^x-.*blocked'
done
