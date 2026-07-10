#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"

REQUIRED_JAVA="$(sed -n 's/^java_version=//p' gradle.properties)"
MINECRAFT_VERSION="$(sed -n 's/^minecraft_version=//p' gradle.properties)"
if [ -z "$REQUIRED_JAVA" ] || [ -z "$MINECRAFT_VERSION" ]; then
  echo "java_version and minecraft_version must be set in gradle.properties." >&2
  exit 1
fi

if [ -n "${JAVA_HOME:-}" ]; then
  JAVA_BIN="$JAVA_HOME/bin/java"
else
  JAVA_BIN="java"
fi

if ! command -v "$JAVA_BIN" >/dev/null 2>&1; then
  echo "JDK $REQUIRED_JAVA is required, but java was not found. Install it and set JAVA_HOME." >&2
  exit 1
fi

JAVA_VERSION="$("$JAVA_BIN" -version 2>&1 | awk -F '"' '/version/ { print $2; exit }')"
JAVA_MAJOR="${JAVA_VERSION%%.*}"
if [ "$JAVA_MAJOR" = "1" ]; then
  JAVA_MAJOR="$(printf '%s' "$JAVA_VERSION" | cut -d. -f2)"
fi

if [ -z "$JAVA_MAJOR" ] || [ "$JAVA_MAJOR" -lt "$REQUIRED_JAVA" ]; then
  echo "JDK $REQUIRED_JAVA is required for Minecraft $MINECRAFT_VERSION. Current java version: ${JAVA_VERSION:-unknown}." >&2
  echo "Set JAVA_HOME to a JDK $REQUIRED_JAVA installation, then rerun scripts/build.sh." >&2
  exit 1
fi

if [ ! -x "./gradlew" ]; then
  echo "Gradle wrapper is missing. Expected ./gradlew pinned to Gradle 9.5.0." >&2
  exit 1
fi

./gradlew build

echo "Built mod jars:"
find build/libs -maxdepth 1 -type f -name "*.jar" -print
