#!/bin/sh
set -eu

mode=${1:-existing}
override=./.generation.env

case "$mode" in
    existing|ollama|timeweb) ;;
    *) echo "Unsupported generation mode: $mode" >&2; exit 2 ;;
esac

docker compose config --quiet
docker logs --since 30m iat-api 2>&1 |
    sed -nE 's/^.*model_provider_failed .*provider_status=([0-9]{3}|None).*$/Previous generation provider status: \1/p' |
    sort -u

if [ "$mode" = ollama ]; then
    available_ram_kib=$(awk '/^MemAvailable:/ { print $2; exit }' /proc/meminfo)
    docker_root=$(docker info --format '{{.DockerRootDir}}')
    available_disk_kib=$(df -Pk "$docker_root" | awk 'END { print $4 }')
    printf 'Available RAM: %s KiB; Docker disk: %s KiB\n' "$available_ram_kib" "$available_disk_kib"
    if [ "$available_ram_kib" -lt 2621440 ] || [ "$available_disk_kib" -lt 3145728 ]; then
        echo "Insufficient free resources for the local model. The API provider was not changed." >&2
        exit 1
    fi

    docker compose --profile ollama up -d ollama
    ready=0
    until docker compose --profile ollama exec -T ollama ollama list >/dev/null 2>&1; do
        ready=$((ready + 1))
        if [ "$ready" -ge 30 ]; then
            echo "Ollama startup timed out. The API provider was not changed." >&2
            exit 1
        fi
        sleep 2
    done
    docker compose --profile ollama exec -T ollama ollama pull qwen2.5:1.5b
    docker compose --profile ollama exec -T ollama ollama run qwen2.5:1.5b "Reply with OK." >/dev/null

    umask 077
    temporary=$(mktemp "$override.XXXXXX")
    trap 'rm -f "$temporary"' EXIT HUP INT TERM
    cat >"$temporary" <<'EOF'
AGENT_LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_AGENT_MODEL=qwen2.5:1.5b
OLLAMA_NUM_CTX=8192
EOF
    mv "$temporary" "$override"
    trap - EXIT HUP INT TERM
elif [ "$mode" = timeweb ]; then
    rm -f "$override"
fi

if [ -f "$override" ]; then
    docker compose --profile ollama up -d --build --remove-orphans
else
    docker compose up -d --build --remove-orphans
fi

attempt=0
until curl -fsS --max-time 3 http://127.0.0.1:7777/openapi.json >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        echo "The backend did not become ready after deployment." >&2
        exit 1
    fi
    sleep 2
done

docker image prune -f
