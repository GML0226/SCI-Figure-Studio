<p align="center">
  <img src="docs/branding/hero.png" alt="SCI Figure Studio — Precision editing for scientific figures" width="100%">
</p>

<p align="center">
  <a href="#v11-更新"><img src="docs/branding/badge-version.svg" alt="v1.1" height="28"></a>
  &nbsp;
  <img src="docs/branding/badge-windows.svg" alt="Windows 10/11 x64" height="28">
  &nbsp;
  <img src="docs/branding/badge-portable.svg" alt="Portable, approximately 42 MiB" height="28">
</p>

<p align="center">
  <strong>让科研图的每个细节，都能直观调整。</strong><br>
  导入绘图源文件或数据，调整文字、图例和布局，保存为可继续编辑的项目。
</p>

<p align="center">
  <a href="https://github.com/GML0226/SCI-Figure-Studio/releases/download/v1.0/ScientificFigureStudio_v1.0_Windows_x64.zip"><img src="docs/branding/button-download.svg" alt="下载 Windows 便携版 v1.0" height="42"></a><br>
  <sub>Windows 便携版 v1.0 · <a href="https://github.com/GML0226/SCI-Figure-Studio/archive/refs/heads/main.zip">下载 v1.1 源码</a></sub>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#主要功能">主要功能</a> &nbsp;·&nbsp;
  <a href="#快捷键">快捷键</a> &nbsp;·&nbsp;
  <a href="https://github.com/GML0226/SCI-Figure-Studio/issues">反馈问题</a>
</p>

---

**SCI Figure Studio** 是一个在本地运行的科研图像编辑工具。你可以导入 Matplotlib 绘图源文件或数据表，通过点击、拖动和属性面板修改图像，再导出 SVG、PDF、PNG 或 TIFF。

Windows 便携版内置运行环境，**解压即可使用，无需安装 Python 或额外绘图软件**。

<p align="center">
  <img src="docs/branding/workflow.png" alt="三个步骤：导入源文件、表格或项目；编辑文字、图例和布局；导出 SVG、PDF、PNG 或 TIFF" width="100%">
</p>

## v1.1 更新

**2026-10-08 补充更新 · 版本仍为 1.1.0 · 构建 `20261008-legend-sync`**

- **无 label 图例补全**：识别实际数据分组，填写名称并实时预览，可选择单个绘图区或整图共享。
- **图例与数据双向联动**：编辑图例示意或对应系列，颜色、纹理、纹理颜色、线型及其他适用样式同步更新；支持一步撤销和保存重开。
- **手工图例迁移**：明确采用已有色块旁的候选名称，核对后生成联动图例，并可隐藏匹配的旧图例。
- **修复柱子变形 / 消失**：移动时保留柱子几何尺寸；点击时的轻微鼠标抖动不会触发拖动。
- **框选与同步移动**：新增工具栏“框选”和 B / V 快捷键，Ctrl / Shift 框选追加，支持柱子与文字混合多选。
- **统一样式**：多选后可统一字体、字号、颜色等适用样式；“多种值”未修改时保留各元素原样。
- **更清晰的选中反馈**：蓝色粗边框、白色衬边、角点、整组范围与数量；边界贴合实际可见部分，不进入导出图像。

## 界面预览

<p align="center">
  <img src="docs/editor_preview.png" alt="SCI Figure Studio v1.1 编辑界面：左侧元素树、中间图像预览、右侧图例标题与布局属性" width="100%">
</p>

<p align="center"><sub>左侧选择元素 · 中间实时预览 · 右侧调整属性</sub></p>

## 添加与联动图例

1. 点击 **添加图例**，核对每个系列；缺少 `label` 也可以直接命名。
2. 选择当前绘图区或整图共享，设置列数、字号与可选标题，点击 **生成联动图例**。
3. 展开左侧图例，选择 **图例示意** 修改填充、纹理、**纹理颜色**、边框、线宽或适用线型/标记；对应数据同步更新。修改任一关联的数据元素，也会同步同系列和图例。

名称可双向修改，文字字体与颜色、位置及数据数值分别保留。生成和属性应用支持 Ctrl+Z 整体撤销，关联关系随 `.sfig` 保存。

现有手工图例可点击 **采用现有图例名称（生成时替换）**，确认后隐藏已匹配旧元素。未命名系列跨面板合并需主动勾选并核对，不会仅凭颜色静默关联。已有原生图例在系列名称可唯一匹配时自动关联；数值着色散点保留颜色映射和色条，不纳入单色系列联动。

可导入 [未命名系列示例](examples/legend_unlabelled.py) 体验补全流程。

<p align="center"><img src="docs/legend_dialog.png" alt="系列命名、定位和共享图例实时预览" width="100%"></p>

## 快速开始

**运行 v1.1 源码**

下载并解压 [main 分支源码](https://github.com/GML0226/SCI-Figure-Studio/archive/refs/heads/main.zip)，在项目根目录使用 Windows Python 3.12 运行以下命令，即可体验图例联动、框选和批量编辑。

```powershell
python -m pip install -r requirements.txt
python src/app.py
```

**使用已发布的 v1.0 便携版**

1. **下载并解压**：[Windows 便携版 · v1.0](https://github.com/GML0226/SCI-Figure-Studio/releases/download/v1.0/ScientificFigureStudio_v1.0_Windows_x64.zip)。
2. **启动程序**：双击 `ScientificFigureStudio.exe`。
3. **导入内容**：打开 `.py` 绘图脚本、Excel/CSV/TSV 表格或 `.sfig` 项目。
4. **调整图像**：点击图中元素，或从左侧元素树选择；修改右侧属性后点击 **应用属性**。
5. **保存与导出**：保存 `.sfig` 以便继续编辑，或导出所需图像格式。

初次使用可以导入便携包中的 `example.sfig`，或通过 **文件 → 打开功能示例** 体验编辑功能。

> v1.1 使用 `SCI_Figure_Studio.exe`，并兼容 v1.0 保存的 `.sfig` 项目。

## 主要功能

| 编辑对象 | 可以调整的内容 |
| :--- | :--- |
| **文字与注释** | 标题、轴标题、刻度和注释的内容、字体、字号、颜色、旋转、位置与对齐 |
| **图例** | 原生图例标题、项目文字、列数、字号、间距、示意图形、边框与位置 |
| **图形元素** | 柱子、形状、线条、散点、热图和色条的常用外观与几何属性 |
| **画布与坐标轴** | 画布尺寸（mm）、绘图区位置与比例、坐标范围、线性/对数尺度、网格和输出 DPI |
| **布局与操作** | 拖动、多选、批量修改、对齐、隐藏、删除，以及添加文字、图例、箭头和矩形 |
| **项目与输出** | 保存可编辑 `.sfig` 项目；导出 SVG / PDF / PNG / TIFF；默认 600 dpi，可调整 |

预览缩放不会改变导出的物理尺寸。SVG 导出保留可编辑文字，方便后续排版。

### 框选与批量编辑

点击工具栏 **框选** 或按 **B**，拖动框住完整可见元素；**Ctrl / Shift** 框选可追加。选中后直接拖动任一选中元素，整组同步移动。在右侧输入字体、字号、文字 / 线条颜色或填充色，点击 **应用属性** 即可批量修改。字体只作用于文字，填充色只作用于适用的图形。

按 **V** 返回移动模式；空白处拖动或 **Alt** 拖动也可临时框选。缩放 / 调字号的 Shift 拖动在移动模式下使用。

## 快捷键

| 操作 | 快捷键 / 手势 |
| :--- | :--- |
| 框选 / 移动模式 | `B` / `V`；框选后可直接拖动选中元素 |
| 追加框选 | `Ctrl` 或 `Shift` + 框选 |
| 临时框选 | `Alt` + 拖动，或在空白处拖动 |
| 撤销 / 重做 | `Ctrl+Z` / `Ctrl+Y` 或 `Ctrl+Shift+Z` |
| 导入 / 保存 / 导出 | `Ctrl+O` / `Ctrl+S` / `Ctrl+E` |
| 项目另存为 | `Ctrl+Shift+S` |
| 移动元素 | 拖动；方向键每次移动 0.2 mm |
| 较大幅度微调 | `Shift` + 方向键，每次移动 1 mm |
| 调整绘图区宽高 | 按住 `Shift` 拖动绘图区 |
| 调整文字字号 | 按住 `Shift` 拖动文字，上移增大、下移减小 |
| 多选 / 删除 / 取消拖动 | `Ctrl` 点击 / `Delete` / `Esc` |
| 预览缩放 | 工具栏 `+` / `−`；图中 `Ctrl` + 滚轮 |

一次完整拖动（包括整组同步移动）或一次“应用属性”计为一步撤销；仅选择元素不新增撤销步骤。历史最多保留 40 步，历史内存上限约 64 MiB；大型图像可能保留较少步数。

## 导入与支持范围

| 输入 | v1.1 支持方式 |
| :--- | :--- |
| **Python 绘图源文件** | 捕获 Matplotlib 脚本生成的 Figure；支持多张图及 `build_figure()` 函数 |
| **Excel / CSV / TSV** | 选择类别列、数值列和图形类型；支持分组柱状图、横向柱状图、折线图、散点图 |
| **`.sfig` 项目** | 恢复已保存的图像和可编辑元素 |
| **PNG / JPG / TIFF** | 作为底图导入；其中栅格化的文字和曲线仍为像素 |

便携版内置 **Matplotlib、NumPy、openpyxl 和 Python 标准库**。为控制体积，未包含 pandas、SciPy、seaborn、PyTorch；使用这些库的脚本可改用内置库，或将数据导出为 CSV/Excel 后导入。

源文件和数据文件保持原有相对位置即可。Python 脚本导入会执行脚本，`.sfig` 会恢复序列化对象，请使用可信来源的文件。标准 Matplotlib 元素可编辑，第三方自定义 Artist 的特殊属性不保证支持。v1.1 支持 SVG 导出，暂不支持完整 SVG 重新解析导入。

<details>
<summary><strong>开发者：从源码运行与构建</strong></summary>

使用 Windows Python 3.12，在仓库根目录执行：

```powershell
python -m pip install -r requirements.txt
python src/app.py
```

重新构建便携 EXE：

```powershell
.\build.ps1
```

构建脚本会创建独立虚拟环境并安装 PyInstaller，程序输出至 `portable/`。普通用户运行便携版无需这些开发依赖。

完整操作指南：[USAGE.md](docs/USAGE.md)。

通用示例：[绘图源文件](examples/source_template.py) · [表格数据](examples/methods.csv)

| 路径 | 内容 |
| :--- | :--- |
| `src/` | 界面、编辑模型、导入模块和行为检查 |
| `assets/` | 程序图标 |
| `examples/` | 通用绘图与数据示例 |
| `docs/` | 界面预览、项目标志和 README 图像 |
| `requirements.txt` | 源码运行依赖 |
| `build.ps1` / `ScientificFigureStudio.spec` | Windows 打包配置 |

`docs/branding/` 中提供 SVG / PNG 标志与横幅，运行 `build_branding.py` 可重新生成。

</details>

---

<p align="center">
  <strong>SCI Figure Studio</strong><br>
  <sub>Precision editing for scientific figures.</sub><br>
  <a href="https://github.com/GML0226/SCI-Figure-Studio/releases">查看发布版本</a> &nbsp;·&nbsp;
  <a href="https://github.com/GML0226/SCI-Figure-Studio/issues">报告问题或建议</a>
</p>

<p align="center"><sub>便携包中保留了内置第三方组件的许可证文件。</sub></p>
