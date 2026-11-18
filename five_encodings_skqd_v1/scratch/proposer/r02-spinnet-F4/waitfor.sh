#!/bin/bash
# wait until file $1 has at least $2 lines matching $3, max $4 seconds
for i in $(seq 1 $4); do
  c=$(grep -c "$3" "$1" 2>/dev/null)
  if [ "$c" -ge "$2" ]; then break; fi
  sleep 1
done
cat "$1"
