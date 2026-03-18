# AI Tooling & Developer Workflows for Garmin Connect IQ (2026)

The Garmin Connect IQ / Monkey C community is small, but by 2026 a handful of well-regarded tools have emerged to help AI assistants (Claude, Copilot, Cursor) write better Monkey C code. None are massive projects — single-digit to low double-digit GitHub stars is "well received" in this niche.

---

## 1. MCP Servers (Claude Code / Cursor Integration)

### garmin-documentation-mcp-server (ztuskes)

**The most directly useful tool for making Claude a good Monkey C programmer.**

- **Repo:** https://github.com/ztuskes/garmin-documentation-mcp-server
- **Stars:** 5 | **Language:** TypeScript | **License:** MIT
- **What it does:** Indexes the full Garmin Connect IQ SDK 8.2.3 documentation (1,407+ files, 33 API modules, 282 classes, 27+ module functions) into a locally searchable MCP server. Gives Claude offline, instant access to the entire SDK reference.
- **Tools it exposes:**
  - `search_garmin_docs` — semantic search across modules, classes, methods, properties, constants, guides
  - `get_module_details` — complete module info with corrected API Level vs SDK version mapping
  - `get_class_details` — class docs with inheritance, methods, SDK context
  - `list_modules` — all 33 SDK modules with stats
  - `get_api_examples` — code examples with syntax guidance
  - `search_device_reference` — device-specific capabilities and memory limits
  - `get_programming_guide` — tutorials and best practices
  - `search_faq` — troubleshooting (fonts, graphics, memory)

**Setup with Claude Code:**
```bash
claude mcp add garmin-documentation node /path/to/garmin-documentation-mcp-server/dist/index.js
```

**Setup with Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "garmin-documentation": {
      "command": "node",
      "args": ["/path/to/garmin-documentation-mcp-server/dist/index.js"]
    }
  }
}
```

**Why it matters:** Monkey C is niche enough that LLMs have weak training data for it. This MCP server gives Claude real-time access to the authoritative API reference, device constraints, and code examples — the biggest single improvement for AI-assisted Monkey C development.

### Context7 (connect-iq docs indexed)

- **URL:** https://context7.com/websites/developer_garmin_connect-iq
- Context7 has indexed the Garmin Connect IQ developer documentation as a library. If you already use the Context7 MCP server, you can query Garmin docs through it without setting up a dedicated server.

### Other Garmin MCP Servers (not for development)

Several MCP servers exist for accessing Garmin *fitness data* (activities, sleep, health metrics). These are for data consumption, **not** for helping write Monkey C code:
- [Taxuspt/garmin_mcp](https://github.com/Taxuspt/garmin_mcp) — Garmin Connect health data
- [eddmann/garmin-connect-mcp](https://github.com/eddmann/garmin-connect-mcp) — activities, sleep, training
- [Nicolasvegam/garmin-connect-mcp](https://github.com/Nicolasvegam/garmin-connect-mcp) — 61 health/fitness tools
- [charlesfrisbee/garmin-workouts-mcp](https://github.com/charlesfrisbee/garmin-workouts-mcp) — workout creation

---

## 2. VS Code Extensions (Code Quality Tools)

### Prettier Extension for MonkeyC (markw65)

**The most feature-rich community tool for Monkey C development.**

- **Repo:** https://github.com/markw65/prettier-extension-monkeyc
- **Stars:** 19 | **Commits:** 493 | **License:** MIT
- **VS Code Marketplace:** `markw65.prettier-extension-monkeyc`
- **What it does:**
  - **Source-to-source optimizer** — replaces `const`/`enum` with literals, constant folding, dead code elimination. Reduces binary size beyond what `-O2` does.
  - **Post-build optimizer** — bytecode-level optimizations on compiled `.prg`/`.iq` files for additional size reductions.
  - **Code formatter** — Prettier plugin for consistent Monkey C style.
  - **IDE features** — Go to Definition, Peek Definition, symbol rename, reference finding, outline mode, context-sensitive completion, hover tooltips, real-time type checking.
- **Why it matters for AI workflows:** If Claude generates Monkey C code, this extension can format it consistently and optimize it further at build time. The optimizer is especially valuable given memory constraints.

### MonkeyC Optimizer (markw65)

The engine behind the Prettier extension, usable standalone.

- **Repo:** https://github.com/markw65/monkeyc-optimizer
- **Stars:** 16 | **Commits:** 1,118 | **License:** MIT
- **Install:** `npm install @markw65/monkeyc-optimizer`
- **What it does:** Source-to-source and post-build optimization. Includes a font analysis tool for computing layouts at build time.
- **Use case:** Integrate into CI/CD pipelines for automated optimization of AI-generated code before deployment.

### Prettier Plugin for MonkeyC (markw65)

The standalone Prettier plugin (no VS Code required).

- **Repo:** https://github.com/markw65/prettier-plugin-monkeyc
- **Install:** `npm install @markw65/prettier-plugin-monkeyc`
- **Use case:** Format Monkey C files from CLI or CI. Uses a Peggy grammar to parse Monkey C.

---

## 3. Docker Containers (Headless Builds & CI/CD)

These let you compile and test Monkey C apps without installing the SDK locally — essential for CI/CD and useful for Claude Code workflows that need to validate builds.

### kalemena/docker-connectiq

- **Repo:** https://github.com/kalemena/docker-connectiq
- **Stars:** 35 | **Commits:** 120 | **License:** MIT
- **Docker Hub:** `kalemena/connectiq`
- **What it does:** Full Connect IQ SDK + Eclipse IDE in a container. Supports `monkeyc` compiler, simulator, USB deployment.
- **CI/CD:** GitHub Actions pipeline included.
- **Last release:** v3.1.9 (older SDK, may need updating for latest SDK).

### waterkip/connectiq-sdk-docker

- **Repo:** https://github.com/waterkip/connectiq-sdk-docker
- **Stars:** 7 | **Commits:** 53
- **What it does:** Containerized SDK for Linux. Makefile-driven build/test. Configurable API version, type checking level, dev key.
- **CI/CD:** GitLab CI config included.
- **Best for:** Linux-first workflows and CI pipelines.

### matco/connectiq-tester (GitHub Action)

- **GitHub Action:** https://github.com/marketplace/actions/connectiq-tester
- **Docker image:** `ghcr.io/matco/connectiq-tester:latest`
- **What it does:** Run Connect IQ test suites in GitHub Actions.
- **Usage:**
  ```yaml
  - uses: matco/action-connectiq-tester@v1
    with:
      device: fenix7
  ```
- **Example workflow:** https://github.com/matco/badminton/blob/dev/.github/workflows/test.yml
- **Note:** Based on CIQ 4.1.4 — check if updated for latest SDK.

### jokarls/donkeybrains

- **Repo:** https://github.com/jokarls/donkeybrains
- **Stars:** 1 | 100% Dockerfile
- **What it does:** Minimal Docker image for `monkeyc` compilation. Mount your source, get a compiled `.prg`.

---

## 4. SDK Management (CLI)

### connect-iq-sdk-manager-cli (lindell)

- **Repo:** https://github.com/lindell/connect-iq-sdk-manager-cli
- **Stars:** 8 | **Language:** Go | **Commits:** 80
- **What it does:** CLI replacement for Garmin's GUI SDK manager. Download SDKs, manage devices, accept licenses — all scriptable.
- **Key features:**
  - Semver range support for SDK versions
  - Download only devices from your manifest file (saves time/space)
  - Auth via OAuth or credentials
  - Designed for CI/CD (env vars, non-interactive mode)
- **Why it matters:** Essential for headless/Docker builds and CI pipelines.

---

## 5. Reference Code & Samples

### Official Garmin Samples

- **Repo:** https://github.com/garmin/connectiq-apps
- Maintained by Garmin. Contains reference apps, Monkey Barrels (shared libraries), and data field examples.
- The SDK itself also ships with a `samples/` directory containing apps like "Comm Watch" (companion app communication).

### Community Samples

- **Repo:** https://github.com/douglasr/connectiq-samples
- Supplements the official samples with additional apps, data fields, watch faces, widgets, and libraries.

### Companion App SDKs (Official)

- **iOS SDK:** https://github.com/garmin/connectiq-companion-app-sdk-ios
- **iOS Example:** https://github.com/garmin/connectiq-companion-app-example-ios
- **Android SDK:** https://github.com/garmin/connectiq-android-sdk
- **Community iOS example (bidirectional):** https://github.com/MatyasKriz/ios-connect-iq-comms

---

## 6. What's Missing (Gaps & Opportunities)

### No CLAUDE.md / Cursor Rules for Monkey C

As of early 2026, **nobody has published a Monkey C-specific CLAUDE.md, .cursorrules, or copilot instructions file.** This is a clear gap. A good one would include:

- Monkey C syntax rules and idioms (it looks like Java but isn't)
- Memory optimization patterns (ByteArray, enum over const, avoid dictionaries)
- Device-specific constraints (target memory budgets by app type)
- Common pitfalls (fatal errors, System.println memory spikes, string overhead)
- Testing patterns (defensive coding over try/catch)
- Resource management (loadResource side effects, bitmap lifecycle)

### No AI-Specific Monkey C Training Data

LLMs have limited Monkey C in their training data. Mitigation strategies:
1. Use the **garmin-documentation-mcp-server** for live API reference
2. Point Claude at the **official samples** repo or local SDK samples
3. Include key Monkey C patterns in your CLAUDE.md project instructions
4. Use the **monkeyc-optimizer** to catch and fix inefficiencies post-generation

### No Monkey C LSP (beyond the VS Code extension)

The official Garmin extension and markw65's Prettier extension provide IDE features, but there's no standalone LSP server that Claude Code could connect to for real-time type checking or diagnostics.

---

## 7. Recommended Setup for AI-Assisted Garmin Development

### Minimal (get started fast)

1. Install the [Garmin VS Code extension](https://developer.garmin.com/connect-iq/reference-guides/visual-studio-code-extension/)
2. Install [Prettier Extension for MonkeyC](https://marketplace.visualstudio.com/items?itemName=markw65.prettier-extension-monkeyc) (formatter + optimizer)
3. Set up the [garmin-documentation-mcp-server](https://github.com/ztuskes/garmin-documentation-mcp-server) for Claude
4. Add Monkey C rules to your project's CLAUDE.md (see section 6 above)

### Full CI/CD pipeline

1. All of the above, plus:
2. [connect-iq-sdk-manager-cli](https://github.com/lindell/connect-iq-sdk-manager-cli) for scripted SDK management
3. [Docker container](https://github.com/kalemena/docker-connectiq) or [GitHub Action](https://github.com/marketplace/actions/connectiq-tester) for headless builds/tests
4. [monkeyc-optimizer](https://github.com/markw65/monkeyc-optimizer) in your build pipeline
5. Context7 or the MCP server for documentation access in Claude Code

### Making Claude write good Monkey C

The biggest levers, in order of impact:

1. **MCP documentation server** — gives Claude the full API reference on demand
2. **CLAUDE.md with Monkey C rules** — teach Claude the idioms, constraints, and pitfalls
3. **Sample code in context** — point Claude at real Monkey C apps (official samples, your own code)
4. **Post-generation optimization** — run markw65's optimizer on Claude's output
5. **Build validation** — compile with `-O2` and check memory via simulator before deploying

---

## Sources

- [Garmin Documentation MCP Server](https://github.com/ztuskes/garmin-documentation-mcp-server)
- [Context7 - Connect IQ Docs](https://context7.com/websites/developer_garmin_connect-iq)
- [Prettier Extension for MonkeyC](https://github.com/markw65/prettier-extension-monkeyc)
- [MonkeyC Optimizer](https://github.com/markw65/monkeyc-optimizer)
- [docker-connectiq](https://github.com/kalemena/docker-connectiq)
- [connectiq-sdk-docker](https://github.com/waterkip/connectiq-sdk-docker)
- [ConnectIQ Tester GitHub Action](https://github.com/marketplace/actions/connectiq-tester)
- [connect-iq-sdk-manager-cli](https://github.com/lindell/connect-iq-sdk-manager-cli)
- [Official Garmin Sample Apps](https://github.com/garmin/connectiq-apps)
- [Community Samples](https://github.com/douglasr/connectiq-samples)
- [Skywork: MCP Server Deep Dive](https://skywork.ai/skypage/en/garmin-ai-connect-iq/1980510913862160384)
- [iOS Companion App Example](https://github.com/MatyasKriz/ios-connect-iq-comms)
