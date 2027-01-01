<p align="center">
  <img src="assets/hero.svg" width="840" alt="Narayan Mishra, @nrynmish. I work on robots, the simulators that test them, and the software around both. Open-source contributor, robotics engineer, software developer.">
</p>

<p align="center">
  <a href="https://github.com/nrynmish?tab=repositories">repositories</a> ·
  <a href="https://github.com/search?q=author%3Anrynmish+is%3Apr+is%3Apublic&type=pullrequests">pull requests</a> ·
  <a href="https://github.com/ugv-dtu">UGV-DTU</a>
</p>

<p align="center">
  <img src="assets/commit-city.svg" width="840" alt="Commit City: the past year of GitHub contributions as a night skyline. Each week is a block, each day a building, and the named towers behind are repositories.">
</p>

### `~/about`

<p align="center">
  <img src="assets/terminal.svg" width="840" alt="Narayan Mishra, Environmental Engineering at Delhi Technological University, team UGV-DTU. Focus: robotics and autonomous systems, open-source engineering, AI/ML and RAG, full-stack development, distributed systems.">
</p>

### `~/projects`

| Project | Description | Technologies |
|:--|:--|:--|
| [**KRAB**](https://github.com/nrynmish/krab) | Collaborative LaTeX workspace: live co-editing, version history, and PDF builds on paired desktop workers. In development. | TypeScript, Next.js, Fastify, Yjs, Rust |
| [**Parocare**](https://github.com/vedantsinggh/parocare) | Multi-tenant platform for home-care agencies, with an agency app and an admin portal. Team project; I contribute. | TypeScript, Fastify, Next.js, PostgreSQL |
| **FURY** (private) | Sales research workspace: finds and ranks prospects, keeps the evidence, and drafts outreach for human review. | Python, FastAPI, Celery, PostgreSQL, Next.js |
| [**UGV Ashwini**](https://github.com/dakshhpanchal/IGVC2025) | UGV-DTU's autonomous ground vehicle for IGVC 2025: lane detection, obstacle avoidance and waypoint navigation. I worked on lane segmentation. | ROS Noetic, C++, Python, LiDAR, RealSense |
| [**ANNA**](https://github.com/nrynmish/anna) | Customer-support agent that retrieves past resolutions, grounds its replies in them, and escalates risky cases to a person. | Python, FastAPI, scikit-learn, RAG |
| [**Mercury**](https://github.com/ugv-dtu/mercury) | UGV-DTU's ROS 2 workspace for UGVC 2026, from simulation to mission control. I worked on the hardware package. | ROS 2 Jazzy, Gazebo, Python, OpenCV |

### `~/open-source`

<!-- open-source:start -->
**2** merged (1 later reverted) · **13** open. Open means under review, not accepted.

| Project | Pull request | Status | Problem it solves |
|:--|:--|:--|:--|
| **Gazebo**<br>`gz‑transport` | [Fix callable service callback overloads](https://github.com/gazebosim/gz-transport/pull/1066) `#1066` | ● merged | Capturing lambdas could not be passed as service callbacks; adds constrained overloads that accept them without breaking existing callers. |
| **Gazebo**<br>`gz‑cmake` | [Fix CMP0219 escaping in gz\_add\_component](https://github.com/gazebosim/gz-cmake/pull/599) `#599` | ● merged, later [reverted](https://github.com/gazebosim/gz-cmake/pull/622) | Generated CMake package configs relied on deprecated CMP0219 escaping. Backed out after downstream build failures; #624 is the follow-up. |
| **Gazebo**<br>`gz‑cmake` | [Preserve REQUIRED\_BY dependencies and generate CMP0219-safe package c…](https://github.com/gazebosim/gz-cmake/pull/624) `#624` | ○ open | Second attempt at the CMP0219 fix, this time keeping dependencies registered through `REQUIRED_BY`. |
| **Gazebo**<br>`ros_gz` | [Add world selection to entity tools](https://github.com/gazebosim/ros_gz/pull/1057) `#1057` | ○ open | Spawn, delete and set-pose tools only worked in a world named `default`; adds `--world` and automatic discovery. |
| **Gazebo**<br>`gz‑sim` | [Fix magnetometer heading transformation in ENU mode](https://github.com/gazebosim/gz-sim/pull/4510) `#4510` | ○ open | Magnetometer readings ignored the world heading in ENU mode. |
| **Kubeflow**<br>`testing` | [feat: add reusable OWNERS validation action](https://github.com/kubeflow/testing/pull/1106) `#1106` | ○ open | Reusable action that checks OWNERS approvers against Kubeflow's team membership. |
| **Dask**<br>`distributed` | [Handle HTTP requests on TCP comm ports](https://github.com/dask/distributed/pull/9455) `#9455` | ○ open | Pointing a browser at a Dask TCP port now gets a clear HTTP 400 instead of a confusing handshake failure. |
| **GRASS GIS**<br>`grass` | [grass.pygrass: Prevent unsafe GridModule cleanup](https://github.com/OSGeo/grass/pull/8464) `#8464` | ○ open | `GridModule` cleanup matched mapsets by name prefix and could delete unrelated ones; tracks ownership instead. |
| **AOSSIE**<br>`Agora‑Blockchain` | [fix: handle aborted anonymous verifier requests](https://github.com/AOSSIE-Org/Agora-Blockchain/pull/269) `#269` | ○ open | An interrupted upload could crash the anonymous verifier process (denial of service). |

<details>
<summary>6 more pull requests</summary>

| Project | Pull request | Status | Problem it solves |
|:--|:--|:--|:--|
| **Kubeflow**<br>`testing` | [Add reusable stale-bot workflow](https://github.com/kubeflow/testing/pull/1107) `#1107` | ○ open | Shared stale-bot workflow so repositories stop maintaining their own copies. |
| **Gazebo**<br>`gz‑sim` | [Fix saving sensors that SdfGenerator doesn't fully support](https://github.com/gazebosim/gz-sim/pull/4524) `#4524` | ○ open | Worlds with certain sensor types on joints could not be reloaded after saving. |
| **Gazebo**<br>`gz‑sim` | [Fix saving Fuel models whose names start with a digit](https://github.com/gazebosim/gz-sim/pull/4523) `#4523` | ○ open | Models such as `55gal_Drum` vanished on save because the name was parsed as a version number. |
| **Gazebo**<br>`gz‑sim` | [Add Pixi setup for CartPole RL example](https://github.com/gazebosim/gz-sim/pull/4521) `#4521` | ○ open | One-command Pixi environment for the CartPole reinforcement-learning example. |
| **Gazebo**<br>`gz‑cmake` | [Update bundled cpplint to 2.0.2](https://github.com/gazebosim/gz-cmake/pull/627) `#627` | ○ open | Moves the bundled linter from cpplint 1.5.4 to 2.0.2, keeping Gazebo's filters. |
| **Gazebo**<br>`gz‑transport` | [Add field selection to gz topic echo](https://github.com/gazebosim/gz-transport/pull/1071) `#1071` | ○ open | Lets `gz topic --echo` print a single, possibly nested, message field. |

</details>
<!-- open-source:end -->

### `~/stats`

<p align="center">
  <img src="assets/stats.svg" width="840" alt="GitHub stats: contributions, streak, pull requests, public repositories, stars, languages and the last 30 days of activity.">
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nrynmish/nrynmish/output/snake-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/nrynmish/nrynmish/output/snake-light.svg">
    <img src="assets/snake-dark.svg" width="840" alt="A snake eating its way through the contribution calendar.">
  </picture>
</p>

### `~/stack`

<p align="center">
  <img src="assets/stack.svg" width="840" alt="Robotics: ROS, ROS 2, Gazebo, RViz, Mavlink, Arduino. Languages: Python, C++, Java, JavaScript, TypeScript, Dart. AI/ML: RAG, LLMs, OpenCV, machine learning. Backend: FastAPI, Node.js, PostgreSQL, Redis. Frontend: Next.js, React, Flutter, Tailwind CSS. Infrastructure: Linux, Docker, Git, GitHub Actions.">
</p>

### `~/activity`

<!-- activity:start -->
**Latest:** had [Complete Parocare remediation: security, agency workflows, scheduling and coverage](https://github.com/dakshhpanchal/parocare/pull/1) merged into dakshhpanchal/parocare, 2026-12-31 UTC.

| Recent commits | Recently updated repos | Recently merged PRs |
|:--|:--|:--|
| `12-30` [test(agent): measure worker patience until…](https://github.com/nrynmish/krab/commit/46aef45fc5bf05344aeb73df9eb208c45fa345e5)<br>krab | `12-30` [krab](https://github.com/nrynmish/krab)<br>TypeScript | `12-31` [Complete Parocare remediation: security, ag…](https://github.com/dakshhpanchal/parocare/pull/1)<br>dakshhpanchal/parocare |
| `12-30` [feat: complete R2 protection and distribute…](https://github.com/nrynmish/krab/commit/766f676a850c40c06331381db67fd6318cc637f9)<br>krab | `12-24` [leela](https://github.com/nrynmish/leela)<br>TypeScript | `12-24` [Fix callable service callback overloads](https://github.com/gazebosim/gz-transport/pull/1066)<br>gazebosim/gz-transport |
| `12-29` [chore: add Google Search Console verificati…](https://github.com/nrynmish/krab/commit/203b6fe7987ee220c84f32fa9291e7b5305984a5)<br>krab | `11-20` [nvidia-kernel-fix](https://github.com/nrynmish/nvidia-kernel-fix)<br>Shell | `12-13` [Fix CMP0219 escaping in gz\_add\_component](https://github.com/gazebosim/gz-cmake/pull/599)<br>gazebosim/gz-cmake (later reverted) |
| `12-29` [test(agent): cover desktop worker interface…](https://github.com/nrynmish/krab/commit/b5579191987e4946be883709387835eef6a1f3fc)<br>krab | `10-17` [achilles](https://github.com/nrynmish/achilles)<br>C++ | `12-11` [fix: sync generated API types](https://github.com/vedantsinggh/parocare/pull/4)<br>vedantsinggh/parocare |
<!-- activity:end -->

---

<p align="center">
  <code>EOF — always building.</code><br>
  <sub>Rebuilt daily (UTC) from the GitHub API. Contribution totals follow GitHub's own calendar, which can include anonymous private activity.</sub>
</p>
