# 第三方组件与分发核对

本目录仅提供流程、参数与检查模板，不随附下列软件、许可证授权或角色资产。打包工程前按锁定版本收集实际许可证、版权声明、修改记录及传递依赖清单。下表用于选型，不能替代对具体分发方案的法律审查。

|组件|许可证提示|发布前核对|
|---|---|---|
|[libuipc / pyuipc](https://github.com/spiriMirror/libuipc)|Apache-2.0|再分发时核对许可证副本、版权与修改标识、适用的 NOTICE 和随包后端。|
|[wildmeshing](https://pypi.org/project/wildmeshing/)|MIT|保留版权和许可声明。另核对实际选用的几何库，如 [fTetWild](https://github.com/wildmeshing/fTetWild/blob/master/LICENSE.MPL2) 与其他链接依赖。|
|[TetGen 核心](https://wias-berlin.de/software/tetgen/FAQ-license.jsp?lang=0)|AGPL-3.0，官方列出第 3 版或后续版本|Python 包装层的 MIT 声明不能代替核心条款。评估组合分发、对应源码提供、修改版网络交互，以及适用版本的商业许可。|
|[pymeshfix](https://github.com/pyvista/pymeshfix)|GPL-3.0，按仓库许可证标示|核对具体发行包的许可正文、元数据和 MeshFix 核心。若分类器与正文不一致，先向维护者澄清，评估源码和再分发义务。|

区分内部离线使用、只交付结果、随应用分发工具或链接库、向外提供网络服务。记录采用的方案、组件版本与责任人。无法满足条款时选择授权合适的替代组件或另行获权。UE、GPU 驱动及工具链、素材、纹理与字体另按各自授权检查。
