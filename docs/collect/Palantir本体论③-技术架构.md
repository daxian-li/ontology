# Palantir本体论③：技术架构

> 作者：轨道笔记 | 日期：2026-07-16 | 来源：今日头条
> 系列：共五篇，本文为第三篇
> 原文链接：https://www.toutiao.com/article/7662987818280567336/

本系列共五篇，这是第三篇。上一篇理解了四维集成模型和读写回路的理论框架。本篇深入工程实现——五大构建块如何定义类型系统，五个微服务如何支撑读写回路，以及从建模到部署的完整方法论。

## 一、五大构建块：类型系统的骨架

### 1. Object Types（对象类型）
Object Type是真实世界实体或事件的Schema定义——如员工、货运、航班、事件。Object实例是特定的一名员工或一次航班。

Object Type的定义包括：Properties（属性定义，含基础类型、格式化、条件格式、编辑控制）、Structs（结构化属性组合）、Shared Properties（跨Object Type共享的属性定义）、Metadata（类型类、渲染提示、状态标记）、Object Type Groups（对象类型分组）。

**关键点：Object是有身份的。** 数据仓库里的一行记录没有身份，只是一个数据点；而Ontology里的一个Object有唯一标识、有类型、有关系、可被操作。这个区别是操作型本体论的基石。

### 2. Link Types（链接类型）
Link Type是两个Object Type之间关系的Schema定义，Link是其单实例。定义包括基数（ONE/MANY）和方向性。**Link Type同样是类型化的——有Schema、有权限、受治理。** 不是一个随意的指针，而是一个有类型约束的关系。

### 3. Action Types（操作类型）
**这是Palantir最核心的创新之一。** Action Type是用户可一次执行的一组变更定义。包括：参数（默认值、过滤下拉框、安全覆盖）、提交条件（操作生效的前置校验）、副作用（通知、Webhook调用）、函数支持的操作（批量执行）、撤销/回退、监控与日志。

传统应用代码中，"修改订单状态"可能就是一个函数调用，没有Schema、没有审计、没有前置校验。而**Action Type将操作定义为类型化的、受治理的事务**。每个操作都有明确的Schema（输入什么参数）、权限（谁能执行）和审计记录（谁在什么时候执行了什么）。

### 4. Functions（函数）
Functions是在Foundry治理执行环境中针对Ontology对象运行的服务端代码。支持TypeScript（v1/v2）和Python。类型包括：查询函数、编辑函数、流式函数、模型集成函数（LLM接口）、通知函数和API调用函数。

**把逻辑放在Functions而非应用代码中，意味着同一个业务逻辑可以被多个应用、多个Agent复用。**

### 5. Interfaces（接口）
Interface是"描述Object Type形状及其能力的Ontology类型"。提供Object Type多态性，使具有共同形状的不同Object Type可以被一致地建模和交互。概念类似于面向对象编程中的Interface或Rust的Trait。

**Interface的理论意义在于将类型多态性引入本体论。** 传统本体论的类层次（OWL的subClassOf）是单继承的包含关系，而Interface允许多个独立的"能力"组合，更接近"组合优于继承"的现代类型系统设计理念。

## 二、后端微服务架构：五个核心服务

### 服务一：Ontology Metadata Service（OMS）
定义本体中存在哪些实体：Object Types、Link Types、Action Types和结构元数据。是模型结构的**真相源**（source of truth）。

### 服务二：Object Databases（对象数据库）
存储索引后的对象数据，优化用于快速检索。存在两代存储架构：V1使用writeback dataset记录编辑，V2以可选的物化数据集替代writeback dataset。V1到V2的演进核心是改善了线性扩展性。

### 服务三：Object Set Service（OSS）
负责服务读取。当应用搜索、过滤、聚合或加载对象时，与OSS通信。OSS是应用层与对象数据之间的查询接口层——专门为Object Set优化的查询引擎，不是通用SQL。

### 服务四：Object Data Funnel
编排写入。从Foundry数据源和Actions Service捕获的用户编辑中读取数据，将内容索引到Object Databases中。保持索引数据与底层源变化的同步，是保证Ontology"实时性"的关键组件。

### 服务五：Actions Service
应用写入。完整执行链路：应用/Agent提交Action → 校验提交条件 → 应用变更到Object Databases → 触发副作用（通知/Webhook）→ 记录审计日志。整个过程是事务性的。

## 三、索引与物化策略：关键工程权衡

Palantir采用**重度物化**策略：源数据不是按需联邦查询，而是被索引到Object Databases中。

- **优势**：查询性能高（无需运行时JOIN）、支持实时订阅、为人类+AI混合团队提供一致的物化视图
- **代价**：存储成本高（数据被复制和索引）、写入延迟（索引需要时间）、架构复杂度高

经典的"空间换时间"决策。联邦查询省存储但查询慢，重度物化费存储但查询快。操作型场景中查询延迟的代价远高于存储成本。

## 四、可操作方法论

### 4.1 建模原则
1. **实体驱动而非表驱动**：Object Type的设计从业务实体出发，而非从源数据表结构出发
2. **语义与动力学共设计**：在定义Object Type时同步考虑其Action Types——实体不仅"是什么"，还要"能做什么"
3. **Interface优先的组合设计**：优先通过Interface定义共享能力，而非通过深层继承层次
4. **属性粒度的安全设计**：在Property级别定义安全策略，而非仅在Object Type级别

建模流程：领域分析 → 数据源映射 → Object Type定义 → Link Type定义 → Action Type定义 → Function定义 → Interface定义 → 权限配置 → 工具绑定

### 4.2 分支与提案审查（Branching & Proposals）
**最具创新性的部分之一**——把软件工程中的版本控制和同行评审直接引入数据建模。

- **Global Branching**：从分支选择器创建分支，分支内的变更不影响main分支
- **Ontology Proposals**：提供四个审查标签页——Proposal Overview、Preview Status、Review Changes（逐项对比）、Changelog

任何对类型系统的变更都必须经过审查和批准，类似于代码的Pull Request。传统本体论的版本控制通常仅限于文件级，缺乏语义级别的变更审查。

### 4.3 权限与安全治理
- **Project权限模型**：基于Project模型，View权限+数据源访问权限
- **Markings（安全标记）**：合取（AND）逻辑，Owner角色也不能绕过
- **CBAC（基于分类的访问控制）**：支持析取组件（OR逻辑），可与Markings组合形成AND+OR混合逻辑

将**多级安全（MLS）模型**引入本体论。AI Agent的安全范围：Agent不能超越其代理人类的权限。

### 4.4 OSDK开发实践
支持TypeScript、Python、Java和OpenAPI Spec。OSDK 2.0线性扩展于Ontology的形状和元数据而非实际大小。**核心价值：将Ontology的类型系统延伸到应用代码中**——类型错误在编译时而非运行时被发现。

### 4.5 South/North Ontology Team协作模型
- **South Ontology Team**：负责数据集成与建模，发布ERD图作为数据契约
- **North Ontology Team**：负责应用开发与价值实现

关键区别：两个团队通过**Ontology类型系统**而非API契约协作。

## 本篇小结

Palantir的工程实现概括为三层：
- **类型系统层**（五大构建块）：定义Ontology的结构
- **微服务层**（五个核心服务）：实现Ontology的运行
- **方法论层**（建模→审查→安全→开发→协作）：规范Ontology的使用

三层叠加，才让"操作型本体论"从理论概念变成了可运行的工程系统。

> 下篇预告：OAG vs RAG——当AI Agent遇到操作型本体论，企业AI的范式正在发生怎样的升级？
