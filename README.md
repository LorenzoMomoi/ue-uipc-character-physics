# UE · libuipc Character Physics

[中文](#中文) · [English](#english) · [安装 / Install](#install) · [参考资料 / References](#references)

用一张约 12 GB 显存的消费级显卡，分阶段做角色软体、衣物和头发的离线仿真，再回到 Unreal Engine 5.7，用原材质检查结果。

A Codex skill for offline soft tissue, clothing and hair simulation on a consumer GPU with about 12 GB of VRAM, with final checks in Unreal Engine 5.7 using the original materials.

**[SKILL.md](SKILL.md)** · [参数 / Parameters](references/parameter_schema.md) · [验收 / Acceptance](references/stage_exit_gates.md) · [排错 / Troubleshooting](references/pitfalls_and_solutions.md)

## 中文

### 第一次做角色物理，写在前面

这是我第一次把一个 3D 角色从身体软组织、贴身织物、多层外衣，一直做到头发和 UE 里的回放验收。我最初只是想弄明白一件事。角色蹲下去的时候，膝盖后面的皮肤怎么挤在一起，贴身的布又会怎么跟着它走？等角色再站起来，刚才压出来的褶皱能不能自然地松开？

真正做起来，最让我吃亏的是太早相信一张看起来还行的图。比如有一次，我检查了外衣和身体，采样帧里确实没查到它们相交。后来把两层裙子单独拿出来互相检查，才发现裙片之间还有不少交叉。还有些地方，仿真用的简化网格看着挺平整，一把位移传回原来的高模，袖子上就多了一道台阶。

说实话，第一次做，很多地方做得很差。衣层之间的穿插没有彻底解决，发束之间也没有查全。有些参数是我在一个角色上来回试出来的，换个体型、换块布，可能就不合适了。把这些问题也写进来，是希望下一位尝试的人知道该从哪儿查起。**如果有处理得很笨、解释得不对的地方，还请大家多多谅解，也欢迎直接指出来。**

### 这个 Skill 能帮你做什么

你可以让 Codex 在自己的角色工程里建立输入清单、规划求解步骤、检查参数和几何结果，或者只读复核一次失败的试验。最适合从一个具体问题开始，例如“坐下时裙子为什么穿进了袜面”。

| 仓库内容 | 用法 |
| --- | --- |
| [工作流程](SKILL.md) | 告诉 Codex 当前可以做哪一步、哪些资产必须保持只读、何时停下来等你看图。 |
| [参数基线](references/parameter_baseline.json) 与 [字段说明](references/parameter_schema.md) | 查看材料、摩擦、压差、收紧率和步长的单位及试调范围。把占位资源键绑定到自己的角色，再做小范围试验。 |
| [故障手册](references/pitfalls_and_solutions.md) | 按症状排查体积锁死、膝侧鼓包、接缝、织纹折面、显存峰值和动作轨迹错配。 |
| [阶段准出表](references/stage_exit_gates.md) | 分开记录仿真壳、高模与引擎读回的结果。没有测过的项目保留为未验证。 |
| [三个辅助脚本](scripts/) | 检查环境、临时映射 Windows 路径、比对发布清单及可疑路径。 |

**使用前请留意范围。** 仓库只提供工作说明、通用参数和检查模板。你需要自备有权使用的角色、骨架动作、原材质和 UE 工程，并在项目中实现或接入建网、求解、回映与导出代码。这里没有角色资产、可直接播放的演示或完整求解器。现有 Skill 正文和技术手册主要使用中文。

### 技术路线

| 阶段 | 做什么 | 最值得看的证据 |
| --- | --- | --- |
| 0 · 输入体检 | 只读保存母版，按皮肤、刚性件、贴身层、外衣和头发分组。核对骨名、逆绑定、单位、轴向与静止姿态。 | 静息自交和层间穿插、设计开口表、原材质正侧背基准图。 |
| U1 · 全身体网格 | 在仿真副本上建连续四面体，用骨代理、肌肉肌腱、脂肪三组权重描述体材料，另缝一层轻表膜。为显示点记录宿主四面体和重心权重。 | 漏口和翻转单元为零，检查嵌入覆盖率、静止重建误差及关节切片。 |
| U2 · 身体大屈曲 | 用稳定型 Neo-Hookean 材料、IPC 接触和区域压差反馈做深蹲往返。用 Wendland C2 核的移动最小二乘法（MLS）还原高模位移，以 8 通道双四元数蒙皮（DQS）衔接手脚。 | 每个子步的最小体积比 `J`、手脚缝宽、膝窝内外开口宽度和回程轮廓。 |
| U3 · 贴身织物 | 从约两万面的薄壳试起，缩短材料静止长度，保留穿着初态。让织物与软体在同一世界双向受力，再用平滑重心权重把位移传回原高模。 | 同一骨姿下比较有无织物时的皮肤压痕、织纹面积、滑移、离肤和穿肤。 |
| U4 · 多动作回归 | 深蹲、抬臂、夹腋、屈肘、刚性座面坐压和穿袜深蹲共用一份 `unified_config.json`。锁定配置及派生材料场摘要。 | 每个动作都覆盖加载、保持和恢复。检查配置 SHA-256 是否一致，改参数后全组重测。 |
| U5 · 合体与交付 | 分三次求解，导出几何序列，逐样本读回，再在 UE 5.7 用原材质、原灯光和固定机位复核。 | 各衣层两两检查，查看最差帧及邻帧，在独立目录用新动作验证发布包。 |

**为什么分三次算？** 我希望让身体和贴身层互相影响，又想给多层衣物的碰撞检测留出显存。具体的取舍是后两次求解只读上游结果。

1. **身体与贴身层** 同步求解，布能压到皮肤。坐压时要用这次坐压的皮肤和织物轨迹，不能拿深蹲结果补上。
2. **多层外衣** 只加载同帧碰撞表面。所有外衣在同一场景里做自接触和层间接触，外衣的反力不会再传回身体。
3. **头发** 固定发根，推进带惯性的引导点，用同帧头面、肩颈与衣领处理碰撞，再还原发片。

整个过程中，保留原渲染网格的拓扑、顶点顺序、UV、材质和灯光。禁止按关节角、动作名或帧号触发修形，也不让布料求解器直接读关节角。**每次只推进一个阶段，必须同时交出定量结果和原材质多角度图，等人工确认后再继续。**

### 硬件与软件

阅读手册和安装 Skill 无需 GPU。下表针对真正运行仿真和渲染的工作站。

| 项目 | 参考条件 |
| --- | --- |
| GPU | 原试验使用 NVIDIA GeForce RTX 4080 Laptop GPU，约 12 GB 显存。预检默认检查设备 0 的总显存是否至少为 11,000 MiB。运行前另查空闲显存。 |
| CPU、内存与磁盘 | CPU 用于几何检查、回映和头发引导点计算。尚未测出最低核心数或内存要求。建议用 SSD，先跑短片段估算空间。一次含 UE 输出的三帧试跑约占 1.6 GB。 |
| 环境 | 原试验使用 Windows、PowerShell 7、Python 3.12 和 `pyuipc` 1.0.1。预检接受 Python 3.10–3.14 和稳定版 `pyuipc >= 1.0.1`。需要与所选安装包兼容的 NVIDIA 驱动。 |
| 渲染 | Unreal Engine 5.7，原试验为 5.7.4。核对采样时间、单位、坐标手性、顶点顺序、法线和材质槽。 |

在原来两段动作里，第一步及贴身层补算的整卡采样峰值为 **4,051–4,419 MiB**，外衣为 **2,713–2,790 MiB**，单独渲染时为 **4,010 MiB**。这些读数包含桌面负载，各阶段分开采样，不能相加。模型密度和接触数量会改变峰值。20 Hz 是示例的输出采样率，实际流程是离线求解和回放。

### 使用示例

完成[安装](#install)后，在自己的角色项目中打开 Codex。第一次建议只做输入检查。下面的目录名是示例，请换成自己的相对路径。

**第一次接入角色**

```text
使用 $ue-uipc-character-physics，只做 Stage 0。
母版在 Source/，保持只读。报告放在 Work/Intake/。
列出部件和骨架映射，检查静息拓扑、自交、衣层顺序和单位。
标出缺少的输入，整理原材质正侧背对照图。不能渲染的项目写明原因。
完成后停下，不进入 U1。
```

**定位贴身层故障**

```text
使用 $ue-uipc-character-physics，只读复核 U3。
深蹲最低点的袜面看起来没有穿肤，但膝窝附近出现一道硬折线。
先核对两组试验的动作和配置，再对照仿真壳、高模与 UE 同帧近景。
列出第一次出现差异的帧、三角面区域和最小间隙。先不要改参数。
```

**复核发布候选**

```text
使用 $ue-uipc-character-physics，审查 U5 发布候选。
外衣对身体的采样交叉数为零，但内外衣之间还有交叉。
请逐层列出已通过、失败和未测项，优先检查最差帧和相邻两帧。
说明还缺哪些独立运行证据，保留原始失败记录，暂不签收。
```

如果你愿意帮我改进，欢迎[提一个 Issue](https://github.com/LorenzoMomoi/ue-uipc-character-physics/issues)。写清阶段、软件版本、动作、预期结果和实测差异就很有帮助。请先去掉姓名、本机路径和无权公开的资产。也可以只用简单几何体复现问题。

---

## English

### A note from a first-timer

This is my first attempt at taking a 3D character all the way from soft tissue to fitted fabric, layered clothing, hair and playback in Unreal Engine. I started with a fairly small question. When a character squats, how does the skin fold behind the knee, and how does the fabric move with it? When the character stands up again, do those folds release naturally?

One mistake I made was trusting a good-looking frame too soon. In one test, I found no intersections between the outer garments and the body at the frames I checked. Then I tested the two skirt layers against each other. They still crossed in quite a few places. In another test, the simulation mesh looked smooth, but a ridge appeared across the sleeve when I transferred the motion back to the render mesh.

Honestly, I did a pretty rough job on parts of this. I never fully solved the intersections between garments, and I didn't finish checking every hair lock against the others. I tuned several values on one character. They might behave quite differently on another body or fabric. I wrote down the failures so the next person has somewhere to start looking. **Please bear with the rough edges, and do tell me where I've made a mistake.**

### What the skill provides

Use Codex in your own project to inventory a character, plan a simulation, inspect a failed test or review a release. A specific question such as “Why does the skirt cut through the fitted layer when the character sits down?” is a good place to start.

| Included | How to use it |
| --- | --- |
| [Workflow](SKILL.md) | Set the current stage, protect approved inputs and tell Codex when to stop for review. |
| [Parameter baseline](references/parameter_baseline.json) and [field guide](references/parameter_schema.md) | Check units and suggested ranges for materials, friction, pressure feedback, fabric prestrain and time steps. Bind the resource placeholders to your character before testing. |
| [Troubleshooting notes](references/pitfalls_and_solutions.md) | Investigate volume locking, knee bulges, open seams, faceted fabric, memory spikes and mismatched motion tracks. |
| [Acceptance criteria](references/stage_exit_gates.md) | Record separate results for the simulation surface, render mesh and engine readback. Keep untested items visible. |
| [Three helper scripts](scripts/) | Check the environment, map temporary Windows drives and audit release hashes and paths. |

**What you'll need to supply.** Bring a character you're allowed to use, skeletal motion, original materials and a UE project. Implement or connect the meshing, simulation, transfer and export code in that project. This repository contains instructions, parameters and checks. It ships without character assets, a playable demo or a complete solver. The skill instructions and detailed reference files are currently written mainly in Chinese.

### Technical workflow

| Stage | Method | Evidence to review |
| --- | --- | --- |
| 0 · Intake | Keep the master read-only. Classify skin, rigid parts, fitted fabric, outer layers and hair. Check bone names, inverse binds, scale, axes and rest pose. | Rest intersections, intended openings and front, side and back views with the original materials. |
| U1 · Volume | Tetrahedralize a continuous simulation copy. Blend bone proxy, muscle/tendon and fat weights. Stitch a thin surface film to the volume. Store a host tetrahedron and barycentric weights for each display point. | No open volume boundaries or inverted elements. Inspect embedding coverage, rest reconstruction error and joint sections. |
| U2 · Deep flexion | Use stable Neo-Hookean elasticity, IPC contact and regional pressure feedback. Transfer displacements with Wendland C2 moving least squares (MLS). Join hands and feet using eight-influence dual quaternion skinning (DQS). | Minimum volume ratio `J` at each substep, seam gaps, inner and outer widths of the knee fold, and recovery on the way up. |
| U3 · Fitted fabric | Start with a thin shell of roughly 20,000 triangles. Shorten material rest lengths while preserving the dressed initial shape. Couple the cloth and body in both directions, then smooth the barycentric transfer to the render mesh. | Compare skin indentation, texture compression, slip, lift-off and penetration at matching poses with and without fabric. |
| U4 · Regression | Use one `unified_config.json` for squats, arm raises, underarm compression, elbow flexion, sitting on a rigid seat and squats with a fitted leg layer. | Check loading, holding and release. Match the configuration SHA-256 and derived material fields. Rerun the full set after tuning. |
| U5 · Assembly | Run the three passes below, export geometry, read back each sample and review fixed views in UE 5.7 with the original materials and lighting. | Test garment pairs, inspect the worst frame and its neighbors, and process a new motion from an isolated release directory. |

**Why three passes?** I wanted fitted fabric to press back on the body while leaving enough GPU memory for garment contact. Later passes consume the earlier results without pushing forces back upstream.

1. **Body and fitted layer.** Solve both together. A seated take needs its own matching skin and fabric tracks. Reusing the squat tracks would break the contact history.
2. **Outer garments.** Load only the current collision surfaces. Solve the garments together with self-contact and inter-layer contact. Their forces do not feed back into the body.
3. **Hair.** Pin the roots, advance inertial guides, collide them with the head, neck, shoulders and collar at the same time sample, then reconstruct the render strands.

Keep the original render topology, vertex order, UVs, materials and lighting intact. Avoid corrections triggered by joint angles, clip names or frame numbers. Cloth solvers must not read joint angles directly. **Run one stage at a time. Wait for human review of both measurements and multiple original-material views before continuing.**

### Hardware and software

Reading the guides and installing the skill require no GPU. The following applies to running the simulation and rendering in your own project.

| Component | Reference setup |
| --- | --- |
| GPU | Tested on an NVIDIA GeForce RTX 4080 Laptop GPU with about 12 GB of VRAM. The default check asks for 11,000 MiB of total memory on device 0. Check free memory separately. |
| CPU, RAM and storage | Geometry checks, transfer and hair guides use the CPU. I haven't established minimum CPU or RAM requirements. Use an SSD and measure a short clip first. One three-frame run with UE output used about 1.6 GB on disk. |
| Environment | Tested with Windows, PowerShell 7, Python 3.12 and `pyuipc` 1.0.1. The checker accepts Python 3.10–3.14 and stable `pyuipc >= 1.0.1`. Use an NVIDIA driver compatible with the selected wheel. |
| Rendering | Unreal Engine 5.7, tested with 5.7.4. Verify timestamps, units, handedness, vertex order, normals and material slots. |

Across two reference motions, sampled **whole-GPU** peaks were **4,051–4,419 MiB** for the body and fitted-layer runs, **2,713–2,790 MiB** for outer garments and **4,010 MiB** during a separate UE render. These numbers include desktop usage. The stages ran separately, so don't add the peaks. Mesh density and contact counts change the result. The example's 20 Hz is an output sampling rate. Simulation and playback are offline.

### Example prompts

After [installation](#install), open Codex in your character project. Replace the sample directories with your own relative paths.

**Start with a new character**

```text
Use $ue-uipc-character-physics for Stage 0 only.
Keep Source/ read-only and write the report to Work/Intake/.
Inventory the parts and bone mapping. Check rest topology, intersections,
layer order and units. List missing inputs and collect front, side and back
views with the original materials. Explain any missing views. Stop before U1.
```

**Diagnose a crease**

```text
Use $ue-uipc-character-physics for a read-only U3 review.
At the bottom of a squat the fabric clears the skin, but a sharp crease
appears behind the knee. Check that the motion and configuration match.
Compare the simulation shell, render mesh and UE close-up at the same time.
Report the first divergent frame, affected triangles and minimum gap.
Leave the parameters unchanged.
```

**Review a release candidate**

```text
Use $ue-uipc-character-physics to review U5.
The sampled garment-to-body count is zero, but two garments still intersect.
List passes, failures and untested pairs. Start with the worst frame and
the frames on either side. Identify missing evidence for an independent run.
Keep the failure records and leave the stage open.
```

If you'd like to help, [open an issue](https://github.com/LorenzoMomoi/ue-uipc-character-physics/issues) with the stage, software versions, motion, expected result and what happened. Please remove names, local paths and private assets. A small reproduction with simple shapes is very welcome.

---

## Install

### 1 · 安装 Skill / Install the skill

Windows PowerShell 7，需预装 Git 和 Codex。以下命令安装到个人目录，在任何项目中可用。若只想在一个项目里使用，请在其根目录运行，将第一行的 `$HOME` 换为 `$PWD`。只选一个位置。

Use PowerShell 7 on Windows with Git and Codex installed. This installs the skill for your user account. For a project-only installation, run it from the repository root and replace `$HOME` on the first line with `$PWD`. Choose one location.

```powershell
$Skills = Join-Path $HOME '.agents/skills'
$Skill = Join-Path $Skills 'ue-uipc-character-physics'
New-Item -ItemType Directory -Force -Path $Skills | Out-Null
git clone https://github.com/LorenzoMomoi/ue-uipc-character-physics.git $Skill
Test-Path (Join-Path $Skill 'SKILL.md')
```

最后一行应返回 `True`。已有 Git 副本可用 `git -C $Skill pull --ff-only` 更新。若已通过其他安装器装入 `~/.codex/skills` 且可以调用，沿用那个副本即可。在 Codex 中输入 `$ue-uipc-character-physics`，未出现时重启 Codex。详见 [Codex Skills 官方说明](https://developers.openai.com/codex/skills/)。

Expect `True` on the last line. Update an existing clone with `git -C $Skill pull --ff-only`. If an installer already placed a working copy in `~/.codex/skills`, keep that copy. Type `$ue-uipc-character-physics` in Codex and restart Codex if it doesn't appear. See the [Codex skills guide](https://developers.openai.com/codex/skills/).

### 2 · 可选的仿真环境 / Optional simulation environment

只有准备运行物理试验时才需要这一步。在同一 PowerShell 会话中切换到**可写的试验目录**，与母版和 Skill 目录分开。下面使用 Python 3.12 启动器和参考版本的绑定。项目另需的建网工具和 UE 请单独准备。

Do this when you're ready to run physics tests. In the same PowerShell session, change to a **writable experiment directory** separate from both the master and the skill. The commands use the Python 3.12 launcher and the reference binding version. Supply the project's meshing tools and UE separately.

```powershell
$Project = $PWD.Path
$Venv = Join-Path $Project '.venv-uipc'
py -3.12 -m venv $Venv
$Python = Join-Path $Venv 'Scripts/python'
& $Python -m pip install 'pyuipc==1.0.1'
& $Python -m pip check
& $Python -B (Join-Path $Skill 'scripts/env_check.py') $Project
```

如果创建环境时中断，且虚拟环境中的 Python 可以运行却提示缺少 pip，在设置好 `$Python` 后执行 `& $Python -m ensurepip --upgrade --default-pip`，再重试安装。若仍提示拒绝访问，请先确认试验目录可写。

If setup stops and the virtual environment's Python runs but reports a missing pip, set `$Python` as above, run `& $Python -m ensurepip --upgrade --default-pip`, then retry the installation. If access is still denied, check that you can write to the experiment directory.

预检只检查解释器、绑定导入、CUDA 驱动与设备总显存。若中文路径影响原生库加载，可用下面的包装器在临时盘符上重试。进入正式建网前，仍要在自己的项目中做一次小型四面体接触试算，检查推进、收敛和读回。

The preflight checks Python, the native import, the CUDA driver and total device memory. If non-ASCII paths interfere with loading, retry on temporary drive letters below. Before building the full volume, run a small tetrahedron contact test in your project and check advancement, convergence and readback.

```powershell
& (Join-Path $Skill 'scripts/run_mapped_drive_template.ps1') -Root $Skill -Venv $Venv -Entry 'scripts/env_check.py'
```

### 3 · 可选的发布检查 / Optional release check

仅当自己的发布目录已生成 `SHA256SUMS.txt` 时使用。每行写入 SHA-256、两个空格和相对路径，覆盖清单自身以外的所有文件。下例假定发布目录为 `Release/`。

Use this once your own release directory contains `SHA256SUMS.txt`. Each line holds a SHA-256 digest, two spaces and a relative path. Include every file except the manifest itself. This example assumes a `Release/` directory.

```powershell
$Release = Join-Path $Project 'Release'
& $Python -B (Join-Path $Skill 'scripts/verify_release_template.py') $Release
```

退出码 `0` 表示静态检查通过，`1` 表示有差异或可疑路径，`2` 表示输入或清单错误。最后还要换目录、隔离旧缓存并用新动作实跑。逐帧零交叉也只能说明已检查的采样时刻，连续时段需要另外做扫掠检测。

Exit code `0` means the static checks passed, `1` flags differences or suspect paths, and `2` indicates an input or manifest error. Run a fresh motion in a separate directory with old caches isolated. Likewise, clean sampled frames cover only those instants. A continuous claim requires swept collision tests.

## References

### 实际用到的工具与经验 / What I used

这套流程来自我第一次做角色物理时的试验记录，尤其是深蹲往返、坐压、织物回映和 UE 读回的对照。下面列出工具在流程中的具体用途。参数和验收门槛是项目经验，换角色时需要重新验证。

I built the workflow from my own squat, seated-contact, fabric-transfer and UE readback tests. These are the tools and the roles they played. The parameters and acceptance targets are project choices that need fresh validation on a new character.

| 工具 / Tool | 用途 / Role |
| --- | --- |
| [libuipc](https://github.com/spiriMirror/libuipc) · [pyuipc](https://pypi.org/project/pyuipc/1.0.1/) | 在 CUDA 上推进四面体、薄壳和摩擦接触。 / Tetrahedra, thin shells and frictional contact on CUDA. |
| [TetGen](https://wias-berlin.de/software/tetgen/) · [wildmeshing](https://pypi.org/project/wildmeshing/) · [pymeshfix](https://github.com/pyvista/pymeshfix) | 建网阶段涉及的四面体化和表面修复工具，按输入选择。 / Options for tetrahedralization and surface repair. Choose according to the input mesh. |
| [libigl](https://libigl.github.io/) · [SciPy](https://scipy.org/) | 检查距离与交叉，查找邻域并应用稀疏回映矩阵。 / Distance and intersection checks, neighborhood search and sparse transfer operators. |
| [Unreal Engine 5.7 · Alembic importer](https://dev.epicgames.com/documentation/en-us/unreal-engine/alembic-file-importer-in-unreal-engine?application_version=5.7) | 抽查几何轨道导入，配合原材质回放复核。 / Spot-check imported geometry tracks alongside original-material playback. |

### 方法延伸阅读 / Further reading

以下论文对应上文的方法，方便追溯原理。这里没有逐篇复现，也没有用论文结果给项目参数背书。

These papers explain the underlying methods. I haven't reproduced each paper's experiments or validated my settings against their results.

- [Li et al. · Incremental Potential Contact (2020)](https://ipc-sim.github.io/) — 大变形接触与势垒 / Contact barriers under large deformation.
- [Smith, de Goes & Kim · Stable Neo-Hookean Flesh Simulation (2018)](https://doi.org/10.1145/3180491) — 软组织弹性模型 / Elasticity for soft tissue.
- [Baraff & Witkin · Large Steps in Cloth Simulation (1998)](https://doi.org/10.1145/280814.280821) — 布料力与隐式积分 / Cloth forces and implicit integration.
- [Kavan et al. · Geometric Skinning with Approximate Dual Quaternion Blending (2008)](https://doi.org/10.1145/1409625.1409627) — 手脚形变与旋转混合 / Blending rotations for limb skinning.

分发前请阅读[第三方许可说明](THIRD_PARTY_NOTICES.md)，并单独核对引擎和资产授权。

Before redistributing a project, review the [third-party notices](THIRD_PARTY_NOTICES.md) and check engine and asset permissions separately.
