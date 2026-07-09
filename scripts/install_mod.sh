#!/usr/bin/env sh
set -eu

script_dir=$(CDPATH= cd "$(dirname "$0")" && pwd)
jar_path=$(find "$script_dir" -maxdepth 1 -type f -name "*.jar" | head -n 1)

if [ -z "$jar_path" ]; then
  echo "No Minecraft Remote jar was found next to this script." >&2
  exit 1
fi

case "$(uname -s)" in
  Darwin)
    mods_dir="$HOME/Library/Application Support/minecraft/mods"
    ;;
  CYGWIN*|MINGW*|MSYS*)
    mods_dir="${APPDATA}/.minecraft/mods"
    ;;
  *)
    mods_dir="$HOME/.minecraft/mods"
    ;;
esac

mkdir -p "$mods_dir"

jar_real=$(cd "$(dirname "$jar_path")" && pwd -P)/$(basename "$jar_path")
for old_jar in "$mods_dir"/minecraft-remote*.jar; do
  [ -e "$old_jar" ] || continue
  old_real=$(cd "$(dirname "$old_jar")" && pwd -P)/$(basename "$old_jar")
  if [ "$old_real" != "$jar_real" ]; then
    rm -f "$old_jar"
  fi
done

cp -f "$jar_path" "$mods_dir/"

echo "Installed $(basename "$jar_path") to $mods_dir."
