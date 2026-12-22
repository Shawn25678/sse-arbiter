#!/bin/sh
# Rebuilds the isolated real-model boss test app. Local testing only, never a release.
cd "$(dirname "$0")/source" || exit 1
dotnet publish desktop/ExileLedger.csproj -c Release -r win-x64 --self-contained true \
  -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -p:NuGetAudit=false \
  -p:DefineConstants=SSE_LOCAL_TEST -p:InformationalVersion=1.0.124+local.model \
  -p:CustomAfterMicrosoftCommonTargets="$(cygpath -w "$(pwd)/../game-model/model.targets" 2>/dev/null || echo ../game-model/model.targets)" \
  -o ../app --nologo
