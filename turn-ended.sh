#!/bin/sh
# Signal only. Never open the plans database or echo host input.
exec >/dev/null 2>&1
cat >/dev/null
folder=${UNSKIP_HOME:-"$HOME/.unskip"}
if [ -d "$folder" ]; then
    touch "$folder/turn-ended"
fi
exit 0
