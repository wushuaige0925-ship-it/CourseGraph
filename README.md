# 课脉 CourseGraph ｜ 数据结构课程问答

一个用 **Agentic RAG 和局部知识图谱检索（GraphRAG）** 回答数据结构课程问题的本地应用。对于“BFS 和 DFS 依赖的结构分别按什么顺序取出元素？”这样的跨章节问题，工作台展示每一步读取了哪些笔记、为什么需要补查，以及每条结论对应的原文。

![问答工作台与证据图谱](运行截图.png)

## 快速开始

下载仓库的 ZIP 并解压，或在终端运行下面的命令。

~~~sh
git clone https://github.com/wushuaige0925-ship-it/CourseGraph.git
cd CourseGraph
python -B -X utf8 server.py --open
~~~

| 方式 | 操作 | 可用功能 |
| --- | --- | --- |
| 离线演示 | 在浏览器中打开下载到本地的 [课程问答演示.html](课程问答演示.html) | 逐步回放 6 个实测问题，查看图谱和原文，无需安装软件 |
| 本地检索 | 运行上面的 Python 命令，Windows 用户也可双击 [start.cmd](start.cmd) | 用 Python 标准库进行图检索、原文摘录、缓存模拟和评测 |
| 大模型问答 | Windows x64 用户按文末说明运行 [setup_model.cmd](setup_model.cmd)，再启动工作台 | 由本地 Qwen3-1.7B 拆解问题、参与检索决策和生成回答 |

服务只监听本机，默认地址为 [127.0.0.1:8776](http://127.0.0.1:8776/)。使用 --open 启动时，若端口已被占用，浏览器会打开终端中显示的新地址。使用期间保留终端窗口，结束时按 Ctrl+C。

打开工作台或点击示例后显示「实测回放」。点击「提问」才会重新执行，完成后显示「本次运行」。取消勾选「本地模型」可以单独观察检索和原文摘录。

## 第一轮　跟着一道题走完整个流程

> BFS 和 DFS 依赖的结构分别按什么顺序取出元素？

1. 点「BFS 与 DFS」，再点右下角「从头演示」。每按一次「下一步」，看一次本步读取的笔记编号。
2. 点「原版对照」。TF-IDF 用词频和逆文档频率衡量词的重要性，再计算问题与笔记的余弦相似度。Top-K 表示取排名最靠前的 K 条。本题旧版的前三条为队列、顺序表、二分查找，只包含一条所需笔记。
3. 点「Agent 轨迹」。程序先用别名找到 S07 和 S08。本次 Qwen 将比较题拆成两个子问题，程序检查拆出的主题是否和原问题匹配，再分别读取两段原文。
4. 点「证据图谱」并查看 S07 和 S08。原文说明 BFS 用队列，DFS 可以用递归或显式栈。还差两种结构取出元素的顺序。本次模型已经建议作答，程序根据题目要求触发补查，沿下表两条路径找到定义。
5. 点击答案旁的编号，读完 S04 和 S03，再用自己的话回答。最后勾选「本地模型」点「提问」，对比这次运行和回放。

| 起点 | 图中关系 | 补读原文 | 得到的事实 |
| --- | --- | --- | --- |
| S07 广度优先搜索 | 使用结构 | S04 队列 | 先进先出，先进入队列的先取出 |
| S08 深度优先搜索 | 可用结构 | S03 栈 | 后进先出，最后压栈的先弹出 |

这里说的顺序是容器的取出规则。DFS 也可用递归实现，具体访问哪个邻居还取决于邻接顺序。

## 第二轮　自己改一个条件

**换一个访问序列**。提问「容量为 2，依次访问 A、B、A、C，LRU 和 FIFO 分别淘汰谁？」。从空缓存开始，第三次访问 A 刷新了 LRU 的最近使用顺序，C 到来时 LRU 淘汰 B，FIFO 淘汰 A。把第三次访问改成 B，再试一次。此时两者都淘汰 A。打开「Agent 轨迹」核对每一步，结果由 Python 模拟器计算。

**试一次资料不足**。提问「这门课的 LRU 实验必须使用哪种编程语言？」。S11 能解释 LRU，无法证明课程要求，因此系统提示需要课程通知。

**加一条自己的笔记**。在 data 目录新建 extra.md，或参考 [示例文件](data/extra.example.md)。把下面两行放在注释之外，保存为 UTF-8。Git 默认忽略个人笔记文件 data/extra.md。

~~~markdown
## X01 滑动窗口
需要按照时间顺序移出过期记录的窗口，可以用[[队列]]保存记录。窗口向前移动时，从队首移出过期条目。
~~~

刷新本机工作台，查看「知识库」出现的第 13 条笔记。提问「滑动窗口依赖哪种结构，按什么顺序取出元素？」。查看 X01 → S04 的连接。删去双层方括号并保留“队列”二字，保存后再问一次，观察补读的来源有何不同。此实验可关掉模型，只观察检索。

## 第三轮　按运行顺序读源码

| 在哪里看 | 负责什么 |
| --- | --- |
| [data/notes.csv](data/notes.csv)、[concepts.json](data/concepts.json)、[links.csv](data/links.csv) | 笔记、别名、关系。每条关系有原文编号和可核对的文字片段。 |
| [graph.py](graph.py) | Graph 初始化时校验来源并建立邻接表。lookup 定位问题中的概念，follow 只沿有正文的关系继续读取。 |
| [agent.py](agent.py) | Agent.run 管理拆题、检索、补查、模拟、拒答与生成。模型可建议「补查」或「作答」，程序限定工具选项，按访问记录去重，最多扩展 3 轮。 |
| [local_model.py](local_model.py)、[runtime_worker.mjs](runtime_worker.mjs) | Python 通过子进程调用 Node 和 llama.cpp，在 CPU 上运行 Qwen3-1.7B Q8_0。工具选择使用受限输出，生成阶段只提供选中的材料。 |
| [data/retrieval.py](data/retrieval.py) | 旧 TF-IDF 只用于比较。新流程独立完成检索。 |
| [server.py](server.py)、[web/app.js](web/app.js) | 提供本机问答接口，显示关系、引用、步骤和检索结果。 |

**如何理解这个项目里的两种技术**　Agentic RAG 负责根据当前证据决定下一步动作，模型与规则共同控制。GraphRAG 负责沿实体关系找到另外一篇相关笔记。这里采用局部图检索，默认 36 个节点、28 条人工整理的关系，未接入微软 GraphRAG 工具包，也没有自动构建社区摘要。

**输出的边界**　程序检查引用编号是否来自本轮已读文档，并按概念和原文片段对齐出处。检查不通过时可以返回原文。编号有效仍可能出现语义错误，尤其需要核对“可以”和“必须”等限定词。工作台中的工具轨迹只记录实际执行的操作。模型缺失或运行失败时仍然可以使用图检索与原文摘录。

## 运行和评测

在项目根目录打开 PowerShell。第一行只使用 Python 标准库，第二行启用本地模型。两条命令最后都会输出相同的检索对照实验。

~~~powershell
python -B -X utf8 walkthrough.py
python -B -X utf8 walkthrough.py --live
python -B -X utf8 walkthrough.py --live "二分查找为什么适合能按下标访问的有序数组？"
python -B -X utf8 -m unittest discover -s tests -v
~~~

[walkthrough.py](walkthrough.py) 用同一组 6 道跨章节题，各方案最多计入 4 条来源。只有找齐该题需要的全部笔记才记为命中。

| 方案 | 找齐来源的题数 |
| --- | ---: |
| 旧版 TF-IDF 取前 4 条 | 4 / 6 |
| 只定位初始实体，不扩展关系 | 2 / 6 |
| 从初始实体沿图补查 | 6 / 6 |

原始 8 道单来源题，两种检索都命中 8 道。4 道资料不足题，新流程全部拒答。以上只衡量这批小样本的检索覆盖和边界处理。题目、别名和关系经人工整理，未做独立盲测，不能把这些数值当作大模型回答准确率。

[完整运行记录](reports/model_runs.json) 中的 18 次端到端测试包含 11 次模型生成、2 次回退到原文、1 次缓存模拟和 4 次拒答。查看 [检索报告](reports/metrics.json) 可逐题核对所需来源和实际命中。15 项单元测试覆盖图谱、工具决策、错误引用、拒答、模拟、离线和扩展笔记。

需要更新报告时按需运行下列命令。它们会依次重写检索报告、端到端记录、演示记录和离线网页。后两项需要按顺序执行。分享前注意这些导出文件可能含有自己添加的笔记。

~~~powershell
python -B -X utf8 evaluate.py
python -B -X utf8 smoke.py
python -B -X utf8 evaluate.py --demo
python -B -X utf8 make_demo.py
~~~

## 可选安装本地模型（Windows x64）

1. 确认可以启动原文摘录模式。测试环境为 Python 3.14.0、Node.js 26.1.0。
2. 若要启用模型，准备好 Python、Node.js 和 npm、curl.exe，双击 setup_model.cmd。脚本只在手动运行时联网安装项目内依赖，从 ModelScope 的 Qwen 官方仓库下载约 1.83 GB 的模型并校验 SHA-256。Git 仓库不含权重和 node_modules。
3. 看到模型测试输出后双击 start.cmd。若下载中断，重新运行安装脚本可续传。若启动后只显示原文摘录，用下列最后一条命令检查安装。

~~~powershell
npm.cmd ci --prefix runtime --ignore-scripts --omit=optional --no-audit --no-fund
python -B -X utf8 download_model.py
python -B -X utf8 check_model.py
~~~

使用 [Qwen3-1.7B-GGUF](https://huggingface.co/Qwen/Qwen3-1.7B-GGUF) 和 [node-llama-cpp](https://node-llama-cpp.withcat.ai/guide/)。正常问答在本机完成，无需 API 密钥。
