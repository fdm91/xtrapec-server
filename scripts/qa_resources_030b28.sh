#!/usr/bin/env bash
# Sourced after cd to project root. No minimum host RAM gate.
# Resource limits apply to QA containers, never to the running stack.
qa_host_memory=$(docker info --format '{{.MemTotal}}')
qa_low_memory=0
case "${QA_LOW_MEMORY:-auto}" in
  auto) if [[ ! "$qa_host_memory" =~ ^[0-9]+$ ]] || (( qa_host_memory < 6442450944 )); then qa_low_memory=1; fi ;;
  1) qa_low_memory=1 ;;
  0) qa_low_memory=0 ;;
  *) echo 'Invalid QA_LOW_MEMORY: use auto, 1 or 0.' >&2; exit 2 ;;
esac
qa_build_args=(--memory="${QA_BUILD_MEMORY:-1536m}")
qa_run_args=(--memory="${QA_RUN_MEMORY:-1536m}" --cpus="${QA_CPUS:-2}")
qa_scan_args=()
if (( qa_low_memory )); then
  qa_build_args=(--memory="${QA_BUILD_MEMORY:-1024m}" --cpu-period=100000 --cpu-quota=100000)
  qa_run_args=(--memory="${QA_RUN_MEMORY:-768m}" --cpus="${QA_CPUS:-1}")
  qa_scan_args=(--memory="${QA_SCAN_MEMORY:-768m}" --cpus="${QA_CPUS:-1}" -e GOMAXPROCS=1 -e GOMEMLIMIT=512MiB)
  printf 'ATTENZIONE / WARNING: low-memory QA (Docker RAM: %s bytes). No RAM gate. Run sequentially; monitor free RAM and swap.\n' "$qa_host_memory" >&2
  printf 'Limits / Limiti: build=%s, regression=%s, scan=%s. BuildKit may not enforce legacy build limits.\n' "${QA_BUILD_MEMORY:-1024m}" "${QA_RUN_MEMORY:-768m}" "${QA_SCAN_MEMORY:-768m}" >&2
fi
