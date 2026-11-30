# Native Upstream HTML Parser Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax for tracking.

**Goal:** Run the actual upstream HTML parser controller over native DOM/script cells with correct source locations and safe navigation cleanup.

**Architecture:** Build isolated source overlays against the immutable native-inline-scripts predecessor. Replace only the parser boundary and add required real upstream controller/tokenizer dependencies. Keep the native transport and admission policy explicit.

**Tech Stack:** pinned Ladybird C++23/Rust, seL4 Microkit ARM64, UTM QEMU/HVF, Python3.

**Spec:** docs/superpowers/specs/2026-11-30-ladybird-native-parser-design.md

## Global Constraints

- Existing separate worktree only; no saved data/regular VM/shared main/Pixel/Wi-Fi mutations.
- No commits/pushes/staging or predecessor source/evidence changes.
- Actual native services and actual upstream cells; no permissive unresolved-symbol link flags or successful fake platform methods.
- Retain 64KiB HTML,512 nodes, existing attribute/depth/formatting/script/resource bounds and host-origin policy.
- Two complete normal disposable4vCPU/HVF cold boots, real input,1600x1000 scanouts at2x; no manual-test requests.

## Review Focus

- Reentrant navigation while parser/script/event callback is active must not continue old parsing or root old realms.
- Parser/DOM source text and admission bounds apply before copying/creating excessive objects.
- Source-line reporting must match hand-counted lines, including preceding newline and errors, and recover to subsequent scripts.
- Delayed resources and readiness must not execute callbacks against a retired Document or duplicate completion.
- Native allocation/GC edge visitation must keep in-flight parser cells alive and release completed/retired state.

### Task 1: Upstream controller integration

**Files:** Create experiments/ladybird-native-parser/{prepare.py,profile.py,bridge.cpp,build.py,compose.py,fixtures.py,fixture_server.py,exercise.py,acceptance.py,verify.py,record.py,runtime_utm.py,README.md}; tests/reproducers local to that directory. Generated upstream overlays/build/evidence in build/ladybird-native-parser only.

**Interfaces:** Consumes immutable native-inline-scripts build/loader/manifest and native NativeHTML::{try_parse,parse,script_count}, NativeScripts session lifecycle. Produces same public entry points backed by HTML::HTMLParser, with native quota hooks and observed real parser ownership, source locations and cleanup.

- [x] Add the hand-counted line-error fixture and run immutable predecessor to observe the source-location failure.
- [x] Build real HTMLParser/HTMLTokenizer, port required native dependencies, replace direct parser host and preserve limits/retirement.
- [x] Add controller/lifecycle/location/quota/navigation tests and observe GREEN with actual guest input and scanouts.
- [x] Run all105 inherited host checks plus focused additions; verify strict link and source fingerprints.
- [x] Run one fresh whole-change review, resolve accepted Important/Critical findings in one RED/GREEN fix pass; no reviewer loop.
- [x] Run two complete normal cold boots with all predecessor regressions and new tests, inspect frames and independently audit sources/artifacts/exact runtime cleanup.
- [x] Record verification and ledger; retain uncommitted worktree/evidence and broad active goal.
