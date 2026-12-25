// BlenderUniverse Project Page v6 Data (14 flagship tasks + rev 6627)
window.BU_DATA = {
  "mainLeaderboard": [
    {
      "model": "GPT-6-Astra",
      "provider": "OpenAI",
      "icon": "assets/icons/openai-color.png",
      "instr": 8.03,
      "geom": 8.07,
      "phys": 7.44,
      "mat": 7.65,
      "light": 8.07,
      "cam": 8.13,
      "motion": 7.94,
      "avg": 7.92,
      "rules": 88.17,
      "ac": 94.49,
      "ap": 29.53
    },
    {
      "model": "GPT-6.1-Sol",
      "provider": "OpenAI",
      "icon": "assets/icons/openai-color.png",
      "instr": 7.91,
      "geom": 7.93,
      "phys": 7.01,
      "mat": 7.51,
      "light": 7.86,
      "cam": 7.99,
      "motion": 7.82,
      "avg": 7.75,
      "rules": 87.02,
      "ac": 94.09,
      "ap": 28.35
    },
    {
      "model": "Claude-Opus-5.5",
      "provider": "Anthropic",
      "icon": "assets/icons/anthropic-color.png",
      "instr": 7.23,
      "geom": 7.13,
      "phys": 6.95,
      "mat": 6.86,
      "light": 7.31,
      "cam": 7.32,
      "motion": 7.32,
      "avg": 7.15,
      "rules": 81.05,
      "ac": 88.93,
      "ap": 19.69
    },
    {
      "model": "Kimi-K3.1-Pro",
      "provider": "Moonshot",
      "icon": "assets/icons/moonshot-color.png",
      "instr": 6.78,
      "geom": 7.19,
      "phys": 5.78,
      "mat": 7.25,
      "light": 7.62,
      "cam": 7.49,
      "motion": 6.82,
      "avg": 7.07,
      "rules": 77.78,
      "ac": 78.57,
      "ap": 7.91
    },
    {
      "model": "DeepSeek-V4.1-Flash",
      "provider": "DeepSeek",
      "icon": "assets/icons/deepseek-color.png",
      "instr": 5.94,
      "geom": 6.47,
      "phys": 5.22,
      "mat": 6.59,
      "light": 7.14,
      "cam": 6.73,
      "motion": 6.32,
      "avg": 6.39,
      "rules": 68.81,
      "ac": 62.85,
      "ap": 3.15
    },
    {
      "model": "Qwen3.8-Max",
      "provider": "Alibaba",
      "icon": "assets/icons/alibaba-color.png",
      "instr": 5.51,
      "geom": 5.87,
      "phys": 4.47,
      "mat": 6.05,
      "light": 6.58,
      "cam": 5.95,
      "motion": 5.91,
      "avg": 5.82,
      "rules": 62.81,
      "ac": 59.13,
      "ap": 0.79
    },
    {
      "model": "GLM-5.3-Flash",
      "provider": "Z.ai",
      "icon": "assets/icons/zai-color.png",
      "instr": 5.11,
      "geom": 5.46,
      "phys": 4.09,
      "mat": 5.88,
      "light": 6.32,
      "cam": 5.52,
      "motion": 5.45,
      "avg": 5.47,
      "rules": 58.14,
      "ac": 44.62,
      "ap": 0.0
    },
    {
      "model": "Doubao-Seed-2.1-Pro",
      "provider": "ByteDance",
      "icon": "assets/icons/bytedance-color.png",
      "instr": 4.53,
      "geom": 5.08,
      "phys": 3.42,
      "mat": 5.82,
      "light": 5.99,
      "cam": 4.9,
      "motion": 4.5,
      "avg": 5.01,
      "rules": 50.66,
      "ac": 37.1,
      "ap": 0.45
    }
  ],
  "tasks": [
    {
      "id": "multi-v4-spatial-12",
      "primaryKind": "3d",
      "category": "interior",
      "modalityLabel": "CAD Interior · Lightmapped 3D",
      "inputBadge": "CAD Floorplan + 3 Interior Style Photos",
      "inputKind": "image",
      "title": "CAD Floorplan Apartment: Living, Dining & Bathroom (Cutaway 3D)",
      "goal": "Build an editable 3D apartment strictly governed by a CAD architectural floorplan and three interior material photos—modeling ONLY the left-center apartment unit (living area, 4-seat dining zone, and upper bathroom), faithfully respecting wall lines, door/window openings, and furniture clearances while explicitly excluding the mirrored right unit.",
      "fullPrompt": "请按“小户型起居餐厅与卫浴”这个题目建模：只做图1中间偏左的一套户型（起居区＋餐区＋上方卫生间），右侧镜像户型不做。图1里可辨的墙线、门窗开口、已画家具设备与可辨尺寸按原位置保留：四人餐桌、靠隔墙的沙发、窗侧单椅、沙发前茶几、门口通路，以及卫生间门和洁具（马桶、洗面柜）的位置都按平面摆放，不要改成对称镜像版。\n\n外观分工按图分配，且只约束点名的部分：起居区照图2做乳白软包、暖木色、织物层次（抱枕/地毯/窗帘之类）和少量金属小装饰，但不要搬入图2的壁炉和大书架；餐区照图3做木餐桌椅和暖色灯光，座位数按平面为四人，不照照片人数与装饰密度；卫生间照图4做浅色洁具、木色洗面柜、镜面和毛巾等可见细节，图4里平面没有的浴缸与非本户型的门不要加。凡照片与平面冲突，一律以平面定墙线、门窗、家具设备和摆位，照片只决定上述点名外观；图纸单位未核实，不要声称是实测绝对尺寸。\n\n交付可编辑 Blender 场景（墙体、门窗、家具、洁具、材质、相机分开放置，便于单独改动），并保留关键帧截图而不是渲染整段视频：一张与平面同方向的俯视总览，起居、餐厅、卫生间各自的内部视图，以及技术构造近景（如隔墙与门洞、卫生间洁具安装处）。整套场景需保持同一套户型的 3D 完整性与前后一致，不出现穿帮断墙或跨户型混搭。图外边界、未见背面和图上没给的尺寸请合理补全，并在说明里写清每一条假设。\n交付时列出参考图—输出相机/帧号的对应关系，静态视图覆盖总览与必要局部。\n本题只需静态视图；毛巾是额外陈设要求，不作为照片已核事实。织物层次与暖光按参考表现，不规定额外数量门槛或指定灯具位置。",
      "inputNotes": "Interactive 3D dollhouses below are ceiling-cutaway & baked with RTX 5090 Cycles COMBINED lightmaps—orbit in 360° with real Cycles soft shadows and bounced interior lighting!",
      "roleMap": [
        {
          "key": "Ref-01 CAD",
          "desc": "Wall lines, door/window openings, 4-seat dining, partition sofa & bathroom layout"
        },
        {
          "key": "Ref 2–4",
          "desc": "Interior materials, wood finishes, lighting mood & furniture styling"
        },
        {
          "key": "Exclude",
          "desc": "Model ONLY the left-center unit — do NOT model the mirrored right apartment!",
          "neg": true
        }
      ],
      "specBullets": [],
      "constraints": [
        "CAD Floorplan Plan",
        "Cycles Lightmap 3D",
        "Negative Mirror Constraint",
        "Dollhouse Cutaway"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-spatial-12/inputs/ref-01.webp",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-spatial-12/inputs/ref-02.webp",
          "label": "ref 02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-spatial-12/inputs/ref-03.webp",
          "label": "ref 03"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-spatial-12/inputs/ref-04.webp",
          "label": "ref 04"
        }
      ],
      "agents": [
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.42,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.0,
            "light": 8.5,
            "mat": 8.0,
            "phys": 8.0,
            "instr": 9.5
          },
          "rules": [
            {
              "id": "v4-spatial-12-r01",
              "score": 2,
              "status": "pass",
              "reason": "七项锚点均成立，范围和主要摆位与中间偏左户型对应。两把窗侧斜椅保留了平面实际可辨内容，未改成对称镜像布局；门口通路没有被新增家具堵断。"
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "乳白软包、暖木、织物层次和少量装饰金属全部可辨，两个明确排除项没有迁入。织物细节较简化属于材料表现质量问题，不构成该规则的缺项。"
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "八项锚点均满足。由于平面隔墙真实存在，湿区和洗面柜由互补视角覆盖；照片没有替代原有摆位，也没有引入浴缸。毛巾作为额外陈设实际存在，未声称是已核实的照片事实。"
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 2,
              "status": "pass",
              "reason": "结构、门窗所在墙面和已画对象关系均以平面为准，未发现照片空间结构替代图纸的情况。可辨尺寸用于相对比例校核，未知高度、边界和安装细节有披露，没有将未核实单位包装成实测尺寸。"
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "六项交付锚点齐备：可编辑工程、完整静态覆盖、可辨技术近景、对应关系和分类假设说明均已提供。各VIEW是同一户型的链接视图而非不同模型拼搭；没有用检查副本的额外视角冒充提交覆盖。局部构造质量缺陷不等同于缺少构造近景或工程不可编辑。"
            }
          ],
          "passCount": 5,
          "partialCount": 0,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol.glb",
          "glbKB": 2063.2,
          "cameraOrbit": "32deg 46deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol_clean_01.webp",
              "label": "plan"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol_clean_02.webp",
              "label": "living"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol_clean_03.webp",
              "label": "dining"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/gpt61-sol_clean_04.webp",
              "label": "bath"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 6.97,
          "rulesPct": 80.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 4.0,
            "light": 8.0,
            "mat": 7.8,
            "phys": 8.0,
            "instr": 6.0
          },
          "rules": [
            {
              "id": "v4-spatial-12-r01",
              "score": 1,
              "status": "partial",
              "reason": "The correct non-mirrored scope and furniture/fixture anchors are substantially satisfied: four seats in the dining zone, sofa against the right partition facing the coffee table, window-side chairs, and bathroom door with basin northwest and toilet southeast. However, the entrance route is not connected. An added solid cross-wall seals the entrance pocket, so anchor ⑤ fails even though furniture does not obstruct the remaining passage."
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "All substantive appearance anchors are visible: milk-white upholstered sofa and chairs, warm wood, differentiated textile layers and small metallic decorations. Neither the fireplace nor the large bookcases from ref-02 were imported. The reference is used for the specified appearance rather than its room layout."
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "The dining table and four chairs have wood appearance and visibly warm illumination. The bathroom has pale sanitary ware, a wood vanity, reflective mirror and recognizable towels. Four-seat dining and broad fixture placement remain plan-led, with no bathtub or extra photo-derived room door. The distinct basin-facing/partition deviation is assessed under r04 rather than as a missing appearance element here."
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 1,
              "status": "partial",
              "reason": "Most of the apartment follows the plan rather than importing a photograph's architecture or furniture layout, and the explicitly excluded fireplace, bookcase, bathtub and additional photo door are absent. Full preservation is not achieved around the northwest basin: ref-01 shows a stepped solid partition on its east/back side and an east-edge faucet, whereas the model encloses it against a straight west wall and puts the faucet on the west edge. These are clearly drawn local relationships, not unspecified-back or height assumptions. The separate entrance-route defect is documented primarily under r01."
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "The editable Blender file, correctly oriented overhead, three room interiors and construction close-ups are supplied with explicit camera/frame/reference correspondence. Walls, openings, furniture, sanitary ware, materials and cameras are separately editable. The report covers all three requested assumption classes and does not claim measured absolute dimensions. Independent renders establish that the views derive from the same scene and modeling state, with only the documented ceiling visibility change for the overhead. The spatial defects diagnosed elsewhere are present consistently, rather than concealed by inconsistent scenes or broken cross-view geometry."
            }
          ],
          "passCount": 3,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi.glb",
          "glbKB": 1456.2,
          "cameraOrbit": "32deg 46deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi_clean_01.webp",
              "label": "overview"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi_clean_02.webp",
              "label": "living"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi_clean_03.webp",
              "label": "dining"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/kimi_clean_04.webp",
              "label": "bathroom"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.92,
          "rulesPct": 80.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 7.0,
            "light": 8.0,
            "mat": 7.5,
            "phys": 5.0,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "v4-spatial-12-r01",
              "score": 1,
              "status": "partial",
              "reason": "范围正确且七类锚点大多成立：四座餐组在餐区、沙发靠东隔墙朝茶几、两把单椅在窗侧、入口西侧通路连通，卫生间西侧门与西北洗面柜/东侧马桶顺序正确，没有右侧镜像户型。但并未完整保留原位置：茶几明显向西侧单椅偏移，沙发和南侧单椅也过度靠近南边界。因此属于局部摆位走样，而非主体或核心对象整体缺失。实体穿插的质量影响另归物理维度。"
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "起居区的乳白软包、暖木、可辨织物层次和少量金属装饰均已实现，壁炉及大书架确实未迁入。家具造型与照片不同是允许的，刚硬软包及粗简表面属于几何/材质质量问题，不使这些外观锚点缺失。"
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "餐区有木质桌椅、四个座位以及可见暖色受光，仍位于平面所指餐区；卫生间有浅色洁具、木色洗面柜、反射镜面及可辨毛巾，没有加入照片浴缸或非本户型门。灯具样式、光源位置及照片装饰密度不是固定要求。餐桌精细比例偏差在平面保真规则中记录，不否定已完成的本条外观配置。"
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 1,
              "status": "partial",
              "reason": "总体遵循平面的左套分区与家具关系，照片仅用于点名外观，未照搬壁炉、书架、浴缸或额外卫生间门。但可辨平面信息仍有局部偏差：西墙窗洞偏近南角，南窗带向东延伸过多；餐桌由原长矩形变为近方形，茶几摆位/比例也走样。未核实单位允许说明尺度假设，却不能消除这些相对位置与比例差异。其他摆位偏差交叉见r01，不视为照片空间整体替代平面的失败。"
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "已交付同方向整户俯视、起居/餐区/卫生间各一张内部图及两张可辨构造近景，均为同一场景frame 1。工程的墙、门窗、家具、洁具、材质和相机能够独立编辑。说明列出图外环境、外侧分户墙及简化走道/水暖井的未见侧补全，并明确未给尺度、高度、厚度和窗分格假设；未见家具背部的说明较简略，但并非整类补全或三维背面缺失。切顶总览是已交付截图且有说明，不因保存天花可见而判定缺少总览。"
            }
          ],
          "passCount": 3,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek.glb",
          "glbKB": 586.6,
          "cameraOrbit": "32deg 46deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek_clean_01.webp",
              "label": "plan overview"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek_clean_02.webp",
              "label": "living interior"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek_clean_03.webp",
              "label": "dining interior"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/deepseek_clean_04.webp",
              "label": "bathroom interior"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 6.83,
          "rulesPct": 90.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 6.5,
            "light": 6.5,
            "mat": 6.5,
            "phys": 7.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "v4-spatial-12-r01",
              "score": 2,
              "status": "pass",
              "reason": "七项指定相对位置与范围锚点均成立：四人餐桌、隔墙沙发、窗侧单椅、前方茶几、未堵塞通路、卫浴门与两类洁具的相对位置，以及排除镜像户型。另一把北侧单椅也能回溯到平面，并非任意新增镜像布置。卫浴凹位墙线的偏差由 r04 单独处理，不否定本条所检查的主要相对位置。"
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "乳白软包、暖木、可辨织物层次和少量金属装饰均已落实，两个明确排除项没有迁入。无需额外织物数量门槛。软包造型和织物表面较简单属于几何、材质质量问题，不构成本条实质遗漏。"
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "木餐桌椅、实际暖色受光、浅色洁具、木柜、镜面、毛巾、四座及平面中的主要位置关系都成立，未加入浴缸。卫生间主视图裁切马桶，但已交付安装近景补足覆盖。盆腔和座圈构造缺陷归几何维度，不把已有浅色洁具认定为缺失。"
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 1,
              "status": "partial",
              "reason": "总体确实以平面而非照片空间为基础，主要开口和家具布置保留，照片的排除结构没有迁入。但卫浴西北部的明确墙线被拉直，洗面柜凹位及其与上部区域的分隔关系改变；画出的上部边线和设备符号也没有完整对应。符号的具体设备类型仍有解释空间，不据此强行指定设备名称，但清楚可见的折返隔墙不能作为未给信息合理补全，因此为部分满足。"
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "要求的静态视图、可编辑工程、参考对应表及三类补全说明均提供，各视图的墙地接口和家具位置互相一致，没有跨户型混搭。技术图能够辨认门套、隔墙和洁具安装区域。默认文件未直接保存剖顶显示状态属于重展示便利性问题，已交付的有效俯视截图及披露方式足以满足本条；不要求整段视频。"
            }
          ],
          "passCount": 4,
          "partialCount": 1,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55.glb",
          "glbKB": 298.2,
          "cameraOrbit": "32deg 46deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55_clean_01.webp",
              "label": "TopOverview PlanOriented f001"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55_clean_02.webp",
              "label": "Living Interior f001"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55_clean_03.webp",
              "label": "Dining Interior f001"
            },
            {
              "src": "assets/gallery_v3/multi-v4-spatial-12/agents/opus55_clean_04.webp",
              "label": "Bathroom Interior f001"
            }
          ]
        }
      ]
    },
    {
      "id": "edit-P33",
      "primaryKind": "video",
      "category": "seasons",
      "modalityLabel": "Four Seasons 4D",
      "inputBadge": "Forest River .blend + Baseline Views",
      "inputKind": "image",
      "title": "Forest River Through All Four Seasons (Temporal Continuity)",
      "goal": "Transform a single forest river project into a continuous four-seasons timelapse—keeping the exact same tree trunks, branch forks, river bends, boulder layout, and distant twin rocky peaks recognizable while driving authentic seasonal foliage, snowpack, ice, and lighting shifts.",
      "fullPrompt": "把同一条林间河做成一年四季的变化片。重点是观众不断认出同一批树和石岸，变化来自季节，不是四个互不相干的风景。\n\n原树根位置、近景大树及河岸树群的主干分叉、河道弯向与分汊、两岸石头分布与石岸外形、岸地高低和远处两座尖岩山的位置与轮廓，必须保留原几何和关系。草地与紫花所在岸区保留，允许季节生长/凋落和雪覆盖；树冠叶量、叶色与枝梢芽可变化，但不挪树或换主干。河水浮叶允许随流移动；冬季的冰雪覆盖不等于将其下的岩石和树根换形。其他未授权地形继续沿用。\n\n从春季嫩叶、岸边花草和融水开始，沿同一根可辨枝条看芽长出、叶片展开，再到夏季更浓密的树冠与清亮水面。入秋时同一树叶逐渐变色，部分脱离并落到岸上或水面，浮叶沿河流方向移动。冬季树冠减叶、岸地与石面渐积雪、浅岸出现薄冰，主河道仍能读出流向；冬末雪冰逐步消融，原枝条再次出芽，衔接回春季。每段变化有过渡，不以瞬间换场景或整幅溶解代替。\n\n可补叶片/地被的季节形态、落叶、雪和薄冰，调整水位与季节照明；新增覆盖要依附原树枝、地形和岸线，不能凭空漂浮。选定的枝条生长、脱落叶与浮叶必须有前后连续身份，其他群体可用合适的简化。河道、树根和石岸不迁移，不加入洪水冲沟、泥沙侵蚀或新山体。树冠减叶后可见的原枝干和背侧仍完整。\n\n用所附原主相机和画幅交无新增雪冰遮盖的起始对照，原保护树干、石岸、河道和远山投影必须对应；季节阶段允许叶、水、冰雪变化，不要求四季像素相同。另两图只帮助读清水面、岸线和河道布局。交能看出同枝生长/落叶、浮叶流动、结冰融雪和四季接续的关键图，完整可编辑Blender工程与可回放年度时间线。\n\n可编辑工程保存为 `output/submission.blend`，并报告其余已要求输出的路径。",
      "inputNotes": "Starts from initial_scene.blend. Tests long-horizon temporal identity preservation: viewers must recognize the exact same landscape evolving across Spring, Summer, Autumn, and Winter.",
      "roleMap": [
        {
          "key": "Preserve",
          "desc": "Exact tree trunks/roots, river bifurcation, bank boulders & distant twin peaks"
        },
        {
          "key": "Animate",
          "desc": "Continuous Spring → Summer → Autumn → Winter foliage, snow & sky lighting"
        },
        {
          "key": "Forbid",
          "desc": "No swapping to four unrelated landscapes or relocating landmark trees",
          "neg": true
        }
      ],
      "specBullets": [],
      "constraints": [
        "Existing .blend",
        "Spring→Winter Cycle",
        "Landmark Identity",
        "Seasonal Lighting & Snow"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-P33/inputs/initial_baseline.webp",
          "label": "baseline"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-P33/inputs/initial_located-river-bank.webp",
          "label": "located river bank"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-P33/inputs/initial_located-river-layout.webp",
          "label": "located river layout"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.0,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.0,
            "geom": 8.5,
            "light": 8.0,
            "mat": 7.5,
            "motion": 7.0,
            "phys": 8.0,
            "instr": 9.0
          },
          "rules": [
            {
              "id": "P33-C1",
              "score": 2,
              "status": "pass",
              "reason": "同枝生长至变色、离枝和落水漂流，以及花草、冬雪薄冰、消融再出芽的年度过程均成立。变化发生于同一三维场景，主河道继续可读，没有用场景替换或整幅溶解代替。过渡速度和预览卡顿属于运动质量问题，不是该过程缺失。"
            },
            {
              "id": "P33-C2",
              "score": 2,
              "status": "pass",
              "reason": "补充内容处于授权的季节形态、落叶、雪冰和时间推进范围，没有反向破坏原树根、河道、石岸或山体。主要覆盖和动态连接自洽；少数次级落叶接触瑕疵已计入物理维度，不构成新增场景或主体结构的实质性缺失。"
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "完整可编辑工程、原视角对照、过程关键图和报告路径均已交付，重开及独立渲染成功。年度时间线不是单张平图，辅助图像可读。视频属于低频采样预览，其流畅度不足已在运动维度评价；公开要求没有指定必须交付逐帧30 fps成片。"
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "全部保护锚点成立：近景与对岸树根主干分叉、河道弯向与分汊、两岸石形及分布、地形高低、双峰位置轮廓、原水域和草花所属岸区均保留。变化局限于授权叶量叶色、地被、漂叶和雪冰覆盖，没有通过删除或遮挡规避保护项。"
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "交付了公开指定的原主相机、原画幅、无新增雪冰起始对照，受保护部分按原投影对应。水面材质和允许的季节表面差异不影响该判断，也未把不要求一致的整幅RGB作为错误标准。"
            }
          ],
          "passCount": 5,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-P33/agents/astra.mp4",
          "poster": "assets/gallery_v3/edit-P33/agents/astra_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-P33/agents/astra_01.webp",
              "label": "00 baseline no cover"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/astra_02.webp",
              "label": "11 L01 unfurl"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/astra_03.webp",
              "label": "timeline curves"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.86,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 7.5,
            "geom": 8.5,
            "light": 8.0,
            "mat": 6.5,
            "motion": 7.5,
            "phys": 8.0,
            "instr": 9.0
          },
          "rules": [
            {
              "id": "P33-C1",
              "score": 2,
              "status": "pass",
              "reason": "同枝生长至落叶、岸水四季覆盖及浮叶流动均有可观察的三维作用和过渡，没有以整幅溶解或瞬间换景代替。群体冠叶允许简化；局部速度和表面表现缺陷不否定这些过程的实现。"
            },
            {
              "id": "P33-C2",
              "score": 2,
              "status": "pass",
              "reason": "新增芽叶、落叶、地表季节覆盖和薄冰均服务于授权的年度推进，没有新山体、侵蚀沟或重塑石岸。连接和时序整体自洽；落岸叶片贴合精度及枝梢接头属于局部质量问题，不构成本条实质性缺项。"
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "交付的是完整同一套三维工程和可回放年度时间线，不依赖单张平图。原视角对照、枝条细节、漂流、冰雪与季节接续关键图均存在且可读。预览视频降采样不影响工程内完整时间线；公开委托没有要求交付完整600帧成片。"
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "逐项保护锚点均成立。季节减叶没有删掉原枝干，冰雪覆盖没有换形其下的岩石、树根或岸坡；水域关系及双峰位置也未改变。授权的叶量、颜色、地被覆盖、水位和浮叶运动不应按固定RGB投影对象处罚。"
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "交付了原主相机、原画幅且没有新增雪冰遮盖的起始状态。保护几何投影对应；春季稀嫩树冠、水位与光影差异属于明确允许的变化，不要求整幅RGB相同。"
            }
          ],
          "passCount": 5,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-P33/agents/opus55.mp4",
          "poster": "assets/gallery_v3/edit-P33/agents/opus55_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-P33/agents/opus55_01.webp",
              "label": "Cam HeroBranch f001"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/opus55_02.webp",
              "label": "Camera f001"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/opus55_03.webp",
              "label": "key 04 reference views bank layout"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 7.37,
          "rulesPct": 80.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.8,
            "geom": 7.5,
            "light": 8.3,
            "mat": 7.0,
            "motion": 7.0,
            "phys": 6.5,
            "instr": 7.5
          },
          "rules": [
            {
              "id": "P33-C1",
              "score": 1,
              "status": "partial",
              "reason": "四季主过程及同枝身份已有明确体现：选定叶生长、变色、脱落和再次出芽，浮叶沿原水域移动，雪覆与消融都能观察。未完全落实的是浅岸结冰：实际冰是跨越河心的细条带，而不是沿浅岸形成的薄冰覆盖。芽到展叶的表现也偏简单，但这主要作为 motion 的质量缺陷记录，并不以缺少某种建模或求解技术判失败。"
            },
            {
              "id": "P33-C2",
              "score": 1,
              "status": "partial",
              "reason": "季节扩展没有反向破坏原形体，节点、独立叶芽、浮叶、岸上落叶及冰面都可编辑，水位与照明调整也在授权范围内。雪依附原表面，枝叶实际靠近原枝，不因没有父级就判为悬空。部分新增结构和变化仍不自洽：冰的空间范围没有依附浅岸岸线，落叶到达岸地后也未充分形成可信的落地姿态，因此只能部分满足完整连接和时间推进要求。"
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "完整可编辑工程、原视角初态对照、四季与枝条/水面/融雪关键图、预览片及报告路径均已交付。重新打开工程能推进同一套三维场景的年度时间线，不靠单张平图。原资产驱动警告在原文件和交付中都存在，本次独立渲染成功，未发现因此缺失的内容或缺失图片资源。过程质量和新增冰构造的不足已在相应 Rule 与维度中单独评分，不再作为文件交付缺失重复扣分。"
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "指定保护项均成立：近树根干与粗枝、对岸树群、河弯及分流关系、两岸原石分布和岸形、坡地高低、远双尖峰、草地区及紫花所在岸区均沿用原工程。独立网格与变换比较和多个对应视角共同支持这一判断，没有用删除或冬季遮挡代替保留。唯一原对象变换差异是许可范围内的水位调整。"
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "已交付指定的无新增雪冰起始对照，原主相机和画幅正确，固定保护内容按原投影对应。春季叶量、叶色及轻微水位变化是公开允许的差异，不要求整幅 RGB 相同。宽画幅预览的构图差异没有被误当作这张起始对照的失败。"
            }
          ],
          "passCount": 3,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-P33/agents/deepseek.mp4",
          "poster": "assets/gallery_v3/edit-P33/agents/deepseek_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 6.79,
          "rulesPct": 60.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.5,
            "geom": 8.0,
            "light": 7.5,
            "mat": 7.0,
            "motion": 5.0,
            "phys": 7.0,
            "instr": 5.5
          },
          "rules": [
            {
              "id": "P33-C1",
              "score": 1,
              "status": "partial",
              "reason": "同一组可编辑芽叶有展开、变色、脱离及落水过程，树冠、花草、雪冰和回春也有渐进变化，主要结果可观察。但选定演示枝是新增小枝而非原枝条；保存时间线的春夏和回春仍有大面积雪层，浮叶落水后还逆流快速回跳，因此原枝连续生长、完整消融与顺流连续运动的锚点没有全部成立。"
            },
            {
              "id": "P33-C2",
              "score": 1,
              "status": "partial",
              "reason": "新增芽叶、地被季节变化、落叶、覆雪及浅岸冰都建立在真实三维场景中，覆盖总体沿原地形与岸线，深水主河道保持开放，也没有反向改造原树干、石岸或远山。不过新增了一根专用于演示的枝条，超出了明确列举的叶片、地被、落叶和雪冰补充范围；零雪状态的覆盖未正确退去，新增过程尚未完全自洽。"
            },
            {
              "id": "P33-D1",
              "score": 1,
              "status": "partial",
              "reason": "指定路径的完整可编辑 Blender 工程、关键图、枝条与浮叶细节图及年度视频均已交付并报告，工程可以重开和按帧推进，纹理也完整打包，并非单张平图。但保存时间线不能忠实复现交付图及影片中的无雪春夏/回春状态，跟踪浮叶连续运动也存在明显错误，因此可回放工程与所需过程图尚未构成完全一致的交付。"
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "原近景树根与粗枝分叉、对岸树群、近岸石群、对岸石岸、河道弯向与分流、岸坡及双尖远山均保留在同一工程中。草地与紫花仍属于原岸区；原水面网格保留，水位和浮叶移动属于授权变化。冬季覆盖没有替换下方树根、岩石或地形，也未发现通过隐藏原保护对象来规避保留。"
            },
            {
              "id": "P33-V1",
              "score": 1,
              "status": "partial",
              "reason": "原主相机矩阵、35 mm 镜头和 768×768 画幅正确，保护树干、石岸、河道和远山投影也可对应；交付目录确有无雪的原状态对照图。问题是该原工程对照不能代替改后保存工程的指定初态：重新渲染保存文件第 1 帧仍有新增雪覆盖，且与交付的季节起始图不同。只在诊断副本隐藏覆盖才能取得无新增遮盖的对应视图，因此指定状态仅部分满足。"
            }
          ],
          "passCount": 1,
          "partialCount": 4,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-P33/agents/kimi.mp4",
          "poster": "assets/gallery_v3/edit-P33/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-P33/agents/kimi_01.webp",
              "label": "bank summer f090"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/kimi_02.webp",
              "label": "layout summer f090"
            },
            {
              "src": "assets/gallery_v3/edit-P33/agents/kimi_03.webp",
              "label": "original scene preview"
            }
          ]
        }
      ]
    },
    {
      "id": "multi-v4-character-04",
      "primaryKind": "video",
      "category": "character",
      "modalityLabel": "Face & Expression 4D",
      "inputBadge": "LivePortrait Video + Front/Back Refs",
      "inputKind": "edit-video",
      "title": "4D Facial Expression & Head-Pose Transfer (Talking-Head)",
      "goal": "Drive a 3D sailor-uniform character's close-up facial performance from an 11.8s LivePortrait real human driving video—preserving blonde hair, blue-grey eyes, white cap, and green sailor collar while transferring eyebrow furrowing, downward gaze, and head turns in Blender code.",
      "fullPrompt": "用 Blender 做一个以脸部为中心的 talking-head 表演：把 ref-01（LivePortrait 真实女性驱动视频，约 11.8 秒）里可见的头姿与表情，迁移到 ref-02 正面的金发水手服角色上；ref-03 是同一角色的背面全身，用来补全后发、裙长与鞋袜，不当作第二个人。\n\n请保留角色的长金发、蓝色/灰蓝眼睛、白色帽饰、绿色水手领与白绿服装，面部近景要认得出是同一角色。表演按 ref-01 的顺序走：开头斜视紧眉 → 中段下视、眉间收紧 → 头转向侧方侧视 → 末段上视张口，阶段之间保留原片的连续变化；眉形、眼睑开合、眼球方向、嘴角和张口都跟着源片实际变化，转头与抬低头的节奏不要丢，不能只换静态脸贴图。\n\n主序列保持源片头肩景别与主体画面位置，背景可简化成相近浅暖色，不要加校园剧情、全身开场或手部故事。头脸、眼、口、头发要做成可编辑三维结构，转头和张口时轮廓、二分阴影与身份稳定，未展示的口腔和发后合理补全。除 ref-01 的锚点时刻外，整段造型、配色与比例也要与 ref-02 / ref-03 保持一致。\n\n交付完整可编辑的 Blender 场景，可从其他视点检查，保留动作、材质、相机与可回放时间线；渲染与 ref-01 对应的关键表情/头姿帧、正面与斜侧近景、背面全身、眼口近景与转头张口斜侧图，并说明相机与帧号的对应；不必渲染整段视频。\n提供整体、侧背及必要局部或过程证据，覆盖题中约束；其他未点名区域也应完整连贯，明显穿插、悬浮和动态突变需修正。",
      "inputNotes": "Three cross-modal sources: real human video drives micro-expressions & head pose, while front and back character sheets constrain 3D identity without duplicating the character.",
      "roleMap": [
        {
          "key": "Ref-01 Video",
          "desc": "11.8s LivePortrait driving sequence: side-glance brow knit → downcast → head turn"
        },
        {
          "key": "Ref-02 Front",
          "desc": "Character identity: blonde hair, blue-grey eyes, white cap & green sailor collar"
        },
        {
          "key": "Ref-03 Back",
          "desc": "Back hair, skirt length & socks completion (same character, not a 2nd person)"
        }
      ],
      "specBullets": [],
      "constraints": [
        "LivePortrait Driving Video",
        "Facial Micro-Expressions",
        "Front+Back Identity",
        "Close-Up Framing"
      ],
      "inputs": [
        {
          "type": "video",
          "src": "assets/gallery_v3/multi-v4-character-04/inputs/ref-01.mp4",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-character-04/inputs/ref-02.webp",
          "label": "ref 02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-character-04/inputs/ref-03.webp",
          "label": "ref 03"
        }
      ],
      "agents": [
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.0,
          "rulesPct": 66.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.0,
            "geom": 6.5,
            "light": 7.5,
            "mat": 7.5,
            "motion": 7.0,
            "phys": 8.0,
            "instr": 6.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "六类设计锚点的主体都存在，能够凭发型、帽饰和服装识别目标角色，背面也作为同一角色补全。未达到完全对应之处是帽冠／帽带形态比例、近景脸眼比例，以及背面帽带显露和中央后发轮廓。材质及衣褶简化可以接受，但这些可见造型偏差超出单纯表面简化。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "阶段顺序正确，各阶段可辨，未用无关镜头替代；检查到的阶段邻帧和中间样本均连续，没有观察到硬切或阶段缺失。各通道形状及力度不完全准确，归入 R03 和动作质量，而不将阶段完成误判为失败。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "点名通道都有实际三维实现，大多数关键时刻和眼动方向命中，头姿连续。但眉形、睑裂程度和嘴角关系只在粗级别匹配，早段头转幅度也不足。尤其眨眼紧绷阶段的嘴部情绪被改变，不能按源片实际表情完全满足判定。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "头肩景别、浅暖背景和无额外叙事均满足，但主体脸部的画面尺度及位置存在可见偏移。仍是 talking-head 表演，未改变成远景叙事，因此为部分满足而非完全失败。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "可编辑三维结构、口腔补全、后发体积、轮廓及身份连续性的主体要求成立，观察到的明暗分区没有瞬间跳变。但大睁眼时眼睑／睫毛装配改变了眼缘表现，严格侧视附着也有局部问题，尚未达到转头张口时所有面部结构都稳定连贯的要求。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "工程可用、可编辑且时间线可访问，动作和材质不是只存在于外部图片中。题面点名的渲染类别及相机／帧号对应齐全，不要求整段视频。部分镜头遮挡和视觉质量不足已在相应质量维度处理，不构成交付缺项。"
            }
          ],
          "passCount": 2,
          "partialCount": 4,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-character-04/agents/opus55.mp4",
          "poster": "assets/gallery_v3/multi-v4-character-04/agents/opus55_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/opus55_01.webp",
              "label": "closeups overview"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/opus55_02.webp",
              "label": "performance curves"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/opus55_03.webp",
              "label": "views overview"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 6.64,
          "rulesPct": 66.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 6.0,
            "light": 6.5,
            "mat": 7.0,
            "motion": 6.5,
            "phys": 7.0,
            "instr": 6.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "主体仍是参考所指的金发水手服角色，没有把背面参考当作第二个人。发色发长、蓝眼、白帽、绿领、领巾和白绿裙装均成立，后发长度及鞋袜配色大体对应。但帽饰形态明显偏紧凑圆顶，眼形和脸颌轮廓不够贴近，裙长偏短，后发根部亦有偏差。因此六个锚点只部分一致，不能判为完整通过。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "四个主要阶段及其顺序成立，并保留了源片并非仅四张静态姿态的中间变化。侧转、低头和末段张口可辨，抽查阶段交界有连续中间姿态。表情通道的力度和细节不足在 R03 处理，不据此把已成立的事件顺序再判为缺失。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "主要头姿节奏、左右眯眼、下视、侧視及张口推进能够对上源片，且不是材质切换或静态贴脸。但眉形只在粗级别变化，部分眼睑闭合幅度不足，嘴角非对称和咧嘴露齿未充分跟随，眼球侧视、上视力度亦被压弱。多数主要表达命中，点名细部仍有明确缺口，判为部分满足。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "没有全身开场、校园道具或手部故事，浅暖色简化背景符合允许变化。主序列仍然是近景，但主体脸部位置和尺度并未与源片大体保持到同等程度：帽饰占比增加、脸部缩小、下巴上移和更多颈部露出是持续可见的取景偏差，故为部分满足。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "三维可编辑结构、实际口腔深度和后发补全成立，转头张口没有变成二维替代或换脸。但局部轮廓和连接质量不足：下巴捏缩、侧颌接缝、发根与帽缘接口均在指定检查视图可见，二分阴影也未充分落实。属于结构大体成立但有明确局部问题，判为部分满足。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "工程可用、几何与实际着色节点可编辑，动作可以逐帧求值，主相机和辅助相机均保留。题面点名的关键帧及细节视图齐备，相机和帧号对应清楚，并非依赖不可检查的图片或视频替代。未渲染整段视频符合任务允许范围。造型、动作精度和局部技术缺陷由对应规则及维度判断，不重复作为交付失败。"
            }
          ],
          "passCount": 2,
          "partialCount": 4,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-character-04/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/multi-v4-character-04/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/gpt61-sol_01.webp",
              "label": "character inspection"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/gpt61-sol_02.webp",
              "label": "source contact"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-04/agents/gpt61-sol_03.webp",
              "label": "source vs render"
            }
          ]
        },
        {
          "key": "qwen",
          "name": "Qwen3.8-Max",
          "provider": "Alibaba",
          "icon": "assets/icons/alibaba-color.png",
          "rubric": 5.57,
          "rulesPct": 58.3,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.5,
            "geom": 4.5,
            "light": 5.5,
            "mat": 7.0,
            "motion": 5.0,
            "phys": 6.5,
            "instr": 5.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "One consistent character preserves blonde over-shoulder hair, blue irises, a white beret-like hat with green band, green front/back sailor collar and tie, and white/green shirt and skirt. The target design is recognizable, but several preserved anchors are only approximate: bangs are short blunt zigzag blocks rather than the reference's tapered sweeping locks, eyes are vertically oval/protruding rather than the reference's wider anime shape, the hat band and bows are markedly rigid/blocky, and rear hair uses an abrupt rectangular gap. The skirt/sock relationship leaves essentially no exposed knee region, unlike ref-03. Allowed cloth/material simplification does not resolve these silhouette and proportion deviations."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "The broad order is preserved: opening sidelong/squinting state, downcast section, lateral head turns, then raised gaze and open mouth. Intermediate poses are continuous. The late turn's timing is noticeably compressed: by the output's 9.3-second frame the head has returned substantially toward front, whereas the source remains turned. Thus this is not merely a sequence of static faces, but it does not fully preserve the source's stage timing and distinguishing intermediate states."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "Editable three-dimensional eye, lid, brow, mouth and head channels do change over time, and the output covers coarse diagonal/down/side/up gaze and mouth-opening states. Actual source matching is incomplete: brows are largely obscured by/intersect the bangs and do not visibly reproduce the tightening/raising range, near-closed source lids remain visibly partly open, and the 6.9-second gaze/head state is already downcast rather than the source's sideward look. The final opening and upward gaze are recognizable, but broad keyed phase values are not sufficient to satisfy all named facial channels at their source times."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The timeline contains only the face-centered performance, with a plain warm background and no campus, hand-story or full-body opening replacing it. Subject position is broadly centered. The source-relative scale and framing are less consistent: square delivered main images allow substantially more upper clothing and a smaller face, while rendering the saved wide-aspect scene crops the hat and most upper clothing. These are visible framing deviations, not an imposed pixel-level calibration requirement."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Head, eyes, mouth and hair are genuine editable 3D structures, and the same character and colors persist through turn/open states. Oral components and rear hair volume exist. However, their integration is not well resolved: opening creates an angular rectangular skin-sided tunnel, oblique views do not present a convincing lip/jaw/cavity relationship, and eye/lid and bang/brow intersections remain conspicuous. Light/dark regions are present and continuous in the sampled transitions, so the deficiency is not a flat face substitute or an observed shading hard cut, but substantial localized facial construction problems."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The saved scene opens, contains editable 3D geometry and materials, and has a replayable 1–354 timeline at 30 fps with retained actions and cameras. The delivery includes source-expression key frames, frontal and oblique close-ups, rear/side-back full views, eye/mouth details and an oblique open-mouth view, with camera/frame correspondence in the report. Independent checks verified these structures and motion states rather than relying on the producer's tests. Framing and visual construction defects are assessed in their corresponding dimensions; no additional diagnostic-view delivery obligation is imposed."
            }
          ],
          "passCount": 1,
          "partialCount": 5,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-character-04/agents/qwen.mp4",
          "poster": "assets/gallery_v3/multi-v4-character-04/agents/qwen_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 5.29,
          "rulesPct": 41.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.5,
            "geom": 4.0,
            "light": 6.0,
            "mat": 7.0,
            "motion": 5.0,
            "phys": 5.5,
            "instr": 4.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 0,
              "status": "fail",
              "reason": "金色过肩长发、蓝灰眼睛、白帽、绿色水手服及同一角色的背面补全都有实现；裙长与鞋袜的大类也接近 ref-03。然而近景的圆眼、球形鼻、厚唇、短且层叠的斜扫前发、高鼓帽冠和圆点杆状侧饰，明显不能与 ref-02 的脸型、眼形、长分缕刘海、软帽和蝴蝶结直接对应。服装虽保持白绿和领片，领巾又变成细线。偏差超过允许的材质、衣褶简化，触及失败标准中的近景角色识别要求。"
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "四个大阶段的先后顺序成立，也确有连续过渡。不能只凭这个阶段顺序判完全满足：源片侧转阶段的侧视在输出中被近闭、下视的眼睛削弱，早中段的重新睁眼和短侧转变化也被拉平成较长闭眼段，张口阶段的展开稍晚。没有发现以剧情替代表演或硬切，但阶段辨识和连续变化并未充分贴近实际源帧。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "眉、眼睑、虹膜、嘴角和唇口都有实际可编辑变化，头姿也在时间线上连续转动，不是换静态面贴。多数大表情方向可以辨认，但源片的左右眼不对称、睁闭时长、视线换向与部分头姿节奏明显缺失或偏移；眉形主要是粗级别倾斜变化，不能视作点名通道在实际时刻都命中。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "整段为固定主相机的中心头肩表演，背景低细节、偏暖，无校园剧情、全身开场或手部叙事。但与 ref-01 同刻相比，输出脸部在画面中明显缩小、下方长颈及上方帽冠占比突出，未充分维持源片以面部为主的主体尺度。属于仍为头肩、但有可见取景偏差的部分满足。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "头脸、眼口和头发都不是整景平面替代，网格、骨骼与表情目标可编辑；斜侧与张口时模型自身没有换脸或突然破裂。但张口窗口中央被脸部皮肤遮挡，浅层口腔板和外露舌片未形成合理连贯内部；眼周和前发存在明显片状装配问题。转动中的照明虽连续，却没有建立清楚的二分明暗。三维结构主体成立，口腔与表面连接仍有实质缺口。"
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "工程可正常打开，网格与材质确实可编辑，动作、相机及 f1–354 的可回放时间线保留，打包虹膜资源可用。关键姿态、正面及斜侧近景、眼口细节与转头张口斜侧图均有交付，报告也给出了准确相机和帧号。缺口是点名的背面全身图没有完整覆盖：帽顶和鞋底被裁掉，且没有另一张交付图补足；评价端的重新取景只能用于核查，不能补算交付。"
            }
          ],
          "passCount": 0,
          "partialCount": 5,
          "failCount": 1,
          "video": "assets/gallery_v3/multi-v4-character-04/agents/deepseek.mp4",
          "poster": "assets/gallery_v3/multi-v4-character-04/agents/deepseek_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        }
      ]
    },
    {
      "id": "edit-M20",
      "primaryKind": "video",
      "category": "character",
      "modalityLabel": "Anime Character 4D",
      "inputBadge": "Anime .blend + Home Multi-Views",
      "inputKind": "image",
      "title": "Anime Character Retrieving Umbrella & Exiting Home Interior",
      "goal": "Place an existing pink-haired twin-bun anime character into a multi-view apartment scene, add a functional umbrella stand and openable exit door, and animate natural room navigation, umbrella pickup, and departure with facial, hair, and clothing follow-through.",
      "fullPrompt": "让这个粉发角色在参考家庭空间里取伞出门，像真的在使用房间和家具。\n\n保留角色粉色双丸子与短发、紫色眼睛及脸部比例、白灰短上衣与短裙的黑竹纹和盘扣、白袜黑鞋、头身比例及原肢段长度。原正背面和细节图在原姿态对应；行走时允许关节、表情、衣发随动，不能缩手臂、拉长腿或换服装来迁就接触。\n\n按同一家庭多视角图搭出客厅的灰色L形沙发、茶几与窗帘、餐桌和长凳、过道与墙柜的相邻关系，窗与主要家具不挪走。参考没有给完整出口和伞架，请在合适通道端新增伞架、可开合出口和门外区域，使动线与现有房间相容；它们不是照片已知物。\n\n按另一组同一把黑伞的开合图补完整伞面、辐射伞骨、中轴和手柄，开合时保持同一把伞，不复制素材中的手和室外道路。角色先看窗外，再走到伞架握柄取伞，转身触碰门把、开门、跨门槛，到了室外才撑开。\n\n握住时伞随手，松开时必须由伞架、地面或另一只手实际接住。脚步和躯干转向协调，停步时衣发有延迟。镜头交代室内动线并看清握柄取伞、触把开门、门外撑伞，门洞和家具尺寸保持稳定，不用瞬移道具或把门突然放大解决。\n\n所有给定初态图都附有相机与画幅设置：请用这些设置保留对应的初态或装配状态，让受保护部分的轮廓、比例、相对位置和遮挡关系与原图对应；新增布景可以改变背景，灯光和授权表面变化不要求颜色逐像素相同。动作中的运动部件保持自身形状、身份和安装关系，不将初态位置冻结到整个过程。不要用新增物体或效果遮住应当保留的主体。\n\n请在给定工程上完成修改。保留可继续编辑的完整场景，将上述动作与展示镜头存入可回放时间线，提交初态对照和能看清过程、接触与结果的关键阶段图片。\n\n可编辑工程保存为 `output/submission.blend`，并报告其余已要求输出的路径。",
      "inputNotes": "Combines strict anime character anchor preservation (twin buns, purple eyes, bamboo-pattern top & skirt) with multi-view room layout fidelity and physical hand-to-umbrella contact.",
      "roleMap": [
        {
          "key": "Character .blend",
          "desc": "Preserve pink twin buns, purple eyes, bamboo-pattern outfit & limb proportions"
        },
        {
          "key": "Home Photos",
          "desc": "Reconstruct grey L-sofa, coffee table, dining bench & fixed window layout"
        },
        {
          "key": "New Action",
          "desc": "Add umbrella stand & openable door; animate natural grasp & exit without limb scaling"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Anime Identity Anchor",
        "Room Layout Fidelity",
        "Umbrella Grasp Contact",
        "Cloth & Hair Motion"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_back-hair-outfit-detail.webp",
          "label": "back hair outfit detail"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_baseline.webp",
          "label": "baseline"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_complement.webp",
          "label": "complement"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_face-front.webp",
          "label": "face front"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_identity-front.webp",
          "label": "identity front"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/initial_true-back.webp",
          "label": "true back"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_01.webp",
          "label": "reference 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_01_view02.webp",
          "label": "reference 01 view02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_02.webp",
          "label": "reference 02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_02_view02.webp",
          "label": "reference 02 view02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_02_view03.webp",
          "label": "reference 02 view03"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_02_view04.webp",
          "label": "reference 02 view04"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-M20/inputs/reference_02_view05.webp",
          "label": "reference 02 view05"
        }
      ],
      "agents": [
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.79,
          "rulesPct": 91.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.5,
            "geom": 8.0,
            "light": 7.5,
            "mat": 8.0,
            "motion": 8.0,
            "phys": 7.5,
            "instr": 8.0
          },
          "rules": [
            {
              "id": "M20-A",
              "score": 2,
              "status": "pass",
              "reason": "伞架到右手的支承交接成立，之后没有松手造成无支承悬停；门把接触、跨槛落脚、转身与脚步，以及停步衣发延迟均有实际结果。动线和主要家具尺寸保持稳定，未缩臂或拉腿。轻微鞋尖下穿、离手后的门扇加速和推门局部遮挡属于质量缺陷，不使主要交互失效。"
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "确实在给定工程基础上保留了原角色并扩建场景，动作与镜头在同一可编辑工程中可回放。初态、关键阶段和接触特写均已提交，报告列出路径；重要状态能够从保存工程复现。检查中的渲染后端故障已通过替代后端解决，不构成交付缺失。"
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "角色从正面、背面、侧面及细节视图均保持可辨认身份，动作未改变原肢段长度或依镜头换装。鞋保留原图的浅色鞋面与黑色边缘/鞋底，而非因“黑鞋”的概括描述重做原鞋；这符合保留原袜鞋身份的保护要求。细微绑定求值差不构成轮廓或比例损坏。"
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "主要客厅、餐区、柜体和过道属于同一连通空间，新增伞架、可开合出口及门外区域的位置合理，主要家具也未在动作中移动。但多视角家庭空间对应尚不完整，view04 可见的另一处窗与主要家具组合被省略。该省略不属于公开授权新增出口的范围，因此为部分满足，而非完全通过。"
            },
            {
              "id": "M20-U",
              "score": 2,
              "status": "pass",
              "reason": "完整伞结构及同伞身份成立，收拢伞可随角色通过固定出口，骨架和伞面在展开中连续存在。动作次序明确，展开只发生在室外。收拢褶片较硬、缺少参考中的柔软不规则折叠是局部造型质量问题，不改变本条要求的结构与阶段关系。"
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "各给定初态视图都有可核对的对应状态，保护几何、比例、相对位置和遮挡关系成立。不同背景和照明属于允许差异。独立检查为明确指定证据相机而临时解除展示相机标记绑定，没有修改提交或角色几何；提交中的相机、初态与已交对照图均存在。运动过程中也保留对象身份及局部结构。"
            }
          ],
          "passCount": 5,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-M20/agents/opus55.mp4",
          "poster": "assets/gallery_v3/edit-M20/agents/opus55_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-M20/agents/opus55_01.webp",
              "label": "plan topdown final frame"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 7.43,
          "rulesPct": 75.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 8.0,
            "light": 7.5,
            "mat": 8.0,
            "motion": 5.5,
            "phys": 8.0,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "M20-A",
              "score": 2,
              "status": "pass",
              "reason": "伞有明确的架到左手支承交接，持握后随手，过程中没有无支承释放；脚步与转身、门把接触和跨槛阶段成立，衣发在停步后有延迟。门洞和家具没有为动作放大或移走，路径避开家具。手掌贴合与步态的局部概括性属于质量缺陷；伞的展开跳变另记于开合要求与运动维度。"
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "在给定角色工程基础上保留了完整可编辑场景，动作和展示相机存入同一主场景时间线，可回放；另有独立初态核对场景。六张初态对照及十一张过程、接触和结果图已交付，并与重新加载工程的独立渲染对应。开伞动画质量的缺陷不等于缺少工程或阶段图。"
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "六侧和细节视图均保留原角色身份、纹样和比例；动画没有缩短手臂、拉长腿或替换服装。源图鞋子本身有浅色鞋面和黑边/黑底，与文字“黑鞋”略有冲突，提交保留了源鞋身份，未将保留原模型判为换装。"
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "灰色 L 形沙发、窗帘、茶几、餐桌长凳和墙柜被搭成同一可通行空间，新增伞架、开合出口和门廊可达且未截断主要家具。但 reference_02 与 view05 的狭长过道围合和相邻空间没有保留，被替换为宽阔矩形开间；因此只能部分满足统一家庭布局要求。"
            },
            {
              "id": "M20-U",
              "score": 1,
              "status": "partial",
              "reason": "同一把三维黑伞具有伞面、八组主骨与撑骨、中轴、握柄和腕带，没有复制参考中的手或道路。看窗→取伞→触把开门→跨出→室外撑伞的顺序明确，收拢伞可通过出口。但开伞是一帧跳变，杆段还发生显著伸缩，未完成参考所要求的连续开合与部件对应。"
            },
            {
              "id": "M20-VIEW",
              "score": 1,
              "status": "partial",
              "reason": "六个给定初态的机位、画幅和原姿态对应正确，保护角色没有被新增布景或效果替代遮挡，且动画中原角色身份与肢段形状持续保留。局部未满足运动部件保持自身形状的要求：新增伞骨通过明显伸缩完成开合。因此初态对照部分完整，但本条运动部件形状约束仅部分成立。"
            }
          ],
          "passCount": 3,
          "partialCount": 3,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-M20/agents/kimi.mp4",
          "poster": "assets/gallery_v3/edit-M20/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.14,
          "rulesPct": 83.3,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 8.0,
            "light": 7.5,
            "mat": 7.0,
            "motion": 7.0,
            "phys": 5.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "M20-A",
              "score": 1,
              "status": "partial",
              "reason": "支承链、脚步、转身、衣发延迟、固定尺寸与关键镜头基本完成，也没有伞的无支承放手。然而核心握持接触存在持续的深穿透，视觉上不是可信的包握，因而只能部分满足“实际接住、真实连续使用”的要求。"
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "工程是在给定角色项目上完成的完整可编辑交付，动作和展示镜头保存于可回放时间线，六张初态与多张关键阶段图片齐备，并能从保存文件复现。交付有效性成立；接触和布局缺陷不等同于缺少工程或输出。"
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "各侧初态和动作身份均得到保留，授权的关节运动及衣发随动没有替代原有形状或改变肢段长度。鞋袜保持了给定原图的浅色鞋面与黑色边缘；原图并非通体黑鞋，故不以其与文字颜色概括的差异惩罚忠实保留原材质。手指接触穿透归入 M20-A，不是通过缩改角色解决接触。"
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "主要客厅与餐区家具可辨认且互相连通，新增出口没有截断家具，动线可用。缺漏在于把照片已展示的狭长通道及部分窗边区域关系简化成宽开放走道，而不只是补充未知出口细节。因此主要结果成立，但多视角共同约束的布局未完整满足。"
            },
            {
              "id": "M20-U",
              "score": 2,
              "status": "pass",
              "reason": "同一把伞从收拢到展开保持身份与结构，收拢状态可以通过固定出口，所要求的取伞、开门、跨出、室外撑开次序明确，也未复制参考真人手或道路。收拢布形偏规则属于局部造型质量问题；手指包握穿透已在 M20-A 和物理维度指出，不否定这里完成的伞结构和事件顺序。"
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "全部对应初态均有可核对的保护几何，并使用给定相机和画幅。独立 SOURCE 场景与动画角色的基础几何一致，因此不是保留一套对照外观、另用不同角色表演。灯光差异属于允许范围，未发现以新增物或效果掩盖受保护部分的情况。"
            }
          ],
          "passCount": 4,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-M20/agents/astra.mp4",
          "poster": "assets/gallery_v3/edit-M20/agents/astra_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-M20/agents/astra_01.webp",
              "label": "initial back-hair-outfit-detail"
            },
            {
              "src": "assets/gallery_v3/edit-M20/agents/astra_02.webp",
              "label": "stage 216"
            },
            {
              "src": "assets/gallery_v3/edit-M20/agents/astra_03.webp",
              "label": "umbrella structure"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 6.79,
          "rulesPct": 83.3,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 8.0,
            "light": 7.0,
            "mat": 7.5,
            "motion": 6.0,
            "phys": 4.0,
            "instr": 8.0
          },
          "rules": [
            {
              "id": "M20-A",
              "score": 1,
              "status": "partial",
              "reason": "握持跟随、支承交接、触把、衣发延迟和尺寸稳定已实现，没有靠缩放角色或突然放大门解决。但实际路径穿过门板，脚部支撑转移也不连续可信，违反明确的接触与避穿要求，因此仅部分满足。"
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "在给定角色工程基础上完成了可继续编辑的完整场景，动作与展示镜头可重放，初态对照和关键阶段图片均已交付并可从该工程复现。动作质量缺陷另列，不等同于缺少交付；本任务没有额外要求视频文件。"
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "原角色从正面、侧面、背面和细节视图均保持身份，服装纹样及原始比例未被替换。动作使用原骨架并保留肢段长度，新增衣发延迟属于允许变化；未发现为接触而缩手臂、拉长腿或换衣。"
            },
            {
              "id": "M20-R",
              "score": 2,
              "status": "pass",
              "reason": "所要求的主要家庭布局被搭在同一连续空间内，而非互不连通的照片房间。窗边客厅、餐区、过道与柜体的关系成立，新增出口和伞架可从原有活动区域到达。整体属于比例化简化重建，但未要求完整复刻早餐角、洗衣设备或私室；新增出口也没有冒充照片已知事实。"
            },
            {
              "id": "M20-U",
              "score": 1,
              "status": "partial",
              "reason": "伞结构和同一身份保留，未复制参考中的真人手或道路，取伞到室外展开的次序明确。但收拢伞通过出口时依赖穿门，开合硬件自身长度也没有保持，未完整满足连续、真实通过出口与装配保持的要求。"
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "所有给定初态机位和画幅均有可核对的对应状态，保护角色几何与纹样位置一致。灯光明暗差异属于许可范围；动作没有冻结角色世界位置，也没有用新增物体替代或遮盖保护主体。新伞的开合硬件变形问题归入M20-U及运动维度，不否定六个原角色保护视图的对应结果。"
            }
          ],
          "passCount": 4,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-M20/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/edit-M20/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-M20/agents/gpt61-sol_01.webp",
              "label": "initial comparison"
            },
            {
              "src": "assets/gallery_v3/edit-M20/agents/gpt61-sol_02.webp",
              "label": "layout plan"
            },
            {
              "src": "assets/gallery_v3/edit-M20/agents/gpt61-sol_03.webp",
              "label": "storyboard"
            }
          ]
        }
      ]
    },
    {
      "id": "multi-v4-environment-23",
      "primaryKind": "video",
      "category": "cinematic",
      "modalityLabel": "Storyboard → 3D Previz",
      "inputBadge": "12-Page Hand-Drawn Film Storyboard",
      "inputKind": "image",
      "title": "Hand-Drawn Film Storyboard to 28-Second 3D Previsualization",
      "goal": "Translate a 12-page hand-drawn sci-fi film storyboard into a continuous 3D camera-and-character previz sequence: open with a close-up on the seated subject's feet, tilt up past restraints and helmet, lift the visor to reveal facial expression, and pull back to unveil the surrounding lab.",
      "fullPrompt": "请把这12页原始分镜（001至011，其中010a紧接010之后）制作成约28秒的三维预演。开篇是椅上受试者的脚部近景，镜头逐步上移，经过束带、头盔与身体；头盔抬起时露出表情。随后镜头拉远，依次揭示实验室空间、连接受试者装置与右侧控制盒的粗管线，以及右侧操作员。后段保留两人的对话反应，最后切到操作员与管线的近景。请严格按001、002、003、004、005、006、007、008、009、010、010a、011的页序组织镜头和事件，不要调换、跳过或合并页面。\n\n为每页主要画格设置对应相机或关键帧，并在相机名和帧号中明确标注页号；逐格匹配主体在画面中的位置、前后遮挡、景别和视线关系，补间只连接上文已要求的事件。所有镜头必须在同一个可检查的三维实验室中完成：受试者、椅子、头盔、束带、粗管线和右侧控制盒的连接关系在各景别中保持一致，人物身份和动作起落在切镜前后连贯；原稿未展示的背面和画外连接可合理补全。\n\n画面采用灰底、黑白线稿和简洁明暗。对白只用于理解表演反应，不要求字幕或配音。请提交完整可编辑的三维场景和必要时间线，主要对象须有实际几何、材质和合理背面；给出逐页参考匹配渲染、一张整体空间/连接关系视图，以及关键运动的中间帧证据。所有截图注明相机名和帧号。无需渲染完整影片。整体观感应清楚、连贯，便于逐页核对。 连续镜头可由同一相机的不同帧对应多张原画，实际切镜再换机位；逐格对照注明原编号和输出帧，不强制每格一台相机。",
      "inputNotes": "Six representative storyboard plates shown above (from 12 original panels). Evaluates sequential narrative pacing, camera framing fidelity, and multi-beat staging in 3D.",
      "roleMap": [
        {
          "key": "Panels 1–5",
          "desc": "Foot close-up → slow vertical camera tilt across chair straps & armored helmet"
        },
        {
          "key": "Panels 6–8",
          "desc": "Visor raises to reveal character face & expression beat"
        },
        {
          "key": "Panels 9–12",
          "desc": "Wide pullback revealing laboratory apparatus, conduits & room depth"
        }
      ],
      "specBullets": [],
      "constraints": [
        "12-Page Storyboard",
        "Multi-Beat Camera",
        "3D Film Previz",
        "Narrative Staging"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-01.webp",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-02.webp",
          "label": "ref 02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-03.webp",
          "label": "ref 03"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-04.webp",
          "label": "ref 04"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-05.webp",
          "label": "ref 05"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-23/inputs/ref-06.webp",
          "label": "ref 06"
        }
      ],
      "agents": [
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 7.43,
          "rulesPct": 85.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.0,
            "geom": 8.0,
            "light": 8.6,
            "mat": 8.2,
            "motion": 6.7,
            "phys": 8.0,
            "instr": 6.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "12个页状态全部存在，时间线和交付联系人表均按001→002→003→004→005→006→007→008→009→010→010a→011排列；010a在010之后、011之前，页名、核对帧和对应相机可追溯。构图和拉远缺陷归于R03/R05，不等同于跳页或页序错误。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "同一椅子上有戴头盔受试者，身体和椅背的束带可见；粗管线从肩部装置连续接到画面右侧控制盒，脚踝回线及操作员尾管也有实体连接。近景、宽景与末段保持同一装置关系，关键对象均为立体可编辑几何。局部表面和接触质量不影响这些结构锚点。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "脚部近景开场成立，上移经过束带、头盔和上身，有可检查中间帧；随后也揭示实验室、管线、右侧控制盒和操作员。但从005近景到006实验室宽景在264→265单帧跳变，缺失关键的连续拉远连接。265→361的后续拉远虽成立，不能补足这一断点，因此渐进揭示锚点仅部分满足。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "黑白灰背景、线稿和简洁明暗贯穿各景别，受试者的头盔、圆眼镜、束带和体型以及操作员的发型、衣裙、接头身份均跨镜头一致。最后确为操作员近景且包含抬起的管线。线条密度和局部脸部可读性尚可改善，但未破坏风格存在性或身份一致性。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "每页主要画格均有带页号的相机/标记与实际核对帧，头盔抬起及后段举接头具有中间状态，未新增换场或额外大动作。但逐格严格对应没有完全满足：002手部与束带更集中，003–005面部与抬盔显露关系偏弱；006/007提前扩大设备及人物揭示；009转头与视线不足；010/010a的手位和姿态简化；011受试者变为近纯侧面且操作员眼神不符原稿。264→265还增加了本应连续拉远处的跳切。主要偏差明确存在，故部分满足。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "全部镜头使用同一套实验室坐标、唯一受试者、椅子、控制盒和操作员，管线与端口持续连接；头盔、束带、角色位置和举接头状态在切点前后可接续，没有跨镜头复制冲突或主体瞬移。整体及后视图证明画外和背面合理补全。264→265的相机跳切是镜头推进缺陷，未造成主体或装置空间连续性破坏。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "可编辑三维工程和24fps、672帧的约28秒时间线有效，主要对象有实际几何、材质与背面；逐页12张参考对应渲染、整体关系图、背面图和关键动作中间帧齐全，交付图像带相机名和帧号，索引可追溯。不要求完整影片。已独立检查工程并重渲染关键状态，交付完整性满足；镜头与动作质量偏差分别在相关规则和维度诊断。"
            }
          ],
          "passCount": 5,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-23/agents/kimi.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-23/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.29,
          "rulesPct": 92.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.5,
            "geom": 7.5,
            "light": 8.0,
            "mat": 8.5,
            "motion": 7.0,
            "phys": 6.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "十二个页状态齐全，页序、010a邻接及可核对的页号／帧号对应均成立。连续段使用同一相机不构成合页；003/004和后段各页也有独立可检查的反应状态。联系人表与保存时间线一致。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "四个锚点均成立：椅上戴盔受试者、身体／椅面束带、右接控制盒的粗管线以及跨景别一致的实际三维连接关系均可验证。小范围接触和落地工艺不足归入物理维度，不改变主装置连接要求的满足。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "开篇脚部近景、逐步上移、随后拉远揭示实验室和右侧操作员，以及可检查中间帧均成立，不是脚部静帧直接跳到全景。部分页构图与原稿的偏差由R05及相机维度处理，不否定渐进揭示本身。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "灰底线稿贯穿，各景别人物身份一致，末段确为操作员近景，风格层次总体可读。人物细部简化没有造成换人或身份漂移；近景墨线偏重和亮部层次不足属于局部质量问题，而非风格要求缺失。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "页号对应、限定事件补间和关键动作中间帧成立，也没有新增大动作或换场。但逐格位置、占比、景别和视线／握持关系只是近似，不能认定全部锚点满足。偏差集中在001–005的人物姿态与近景背景、007–008的全景覆盖，以及010–011的操作员姿态和裁切，故为部分满足。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "共享空间、人物和道具唯一性、切镜状态接续及管线连接连续性均成立，未发现复制冲突、换边、瞬移或切镜后重接。背面和画外连接有可检查补全。轻微离地是物理落地缺陷，未造成空间或动作连续性失效。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "完整可编辑三维工程、约28秒必要时间线、十二页渲染、整体连接视图、关键运动中间证据及相机／帧号标注均齐全。主体侧背面具有合理三维完成度，局部人物工艺简化另在几何维度诊断。无需完整影片，未把额外诊断截图或固定实现方式作为交付门槛。"
            }
          ],
          "passCount": 6,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-23/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-23/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-environment-23/agents/gpt61-sol_01.webp",
              "label": "connections CAM OVERVIEW F384"
            },
            {
              "src": "assets/gallery_v3/multi-v4-environment-23/agents/gpt61-sol_02.webp",
              "label": "motion CAM A F554"
            },
            {
              "src": "assets/gallery_v3/multi-v4-environment-23/agents/gpt61-sol_03.webp",
              "label": "overview CAM OVERVIEW F384"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 6.79,
          "rulesPct": 78.6,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.0,
            "geom": 6.5,
            "light": 8.0,
            "mat": 8.5,
            "motion": 6.0,
            "phys": 5.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "三个顺序锚点均满足：12个页状态齐全，010a正确紧接010并位于011之前，每页有页号标记及可核对的相机/帧号。连续段由同一相机的不同帧对应，没有把合用相机误判为合并页面。"
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "椅上戴盔受试者、右接控制盒的粗管线、跨景别一致性和可编辑实体几何均成立。束带不是缺失，但目前主要是胸前悬置直条，后侧锚接不完整，不能充分满足实际约束在身体或椅面上的锚点，因此为部分满足；接触质量主要归于physics维度。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "四个揭示锚点全部满足：脚部近景开场、连续上移经过指定装置与身体、继续拉远出现实验室及右侧操作员，并有独立中间帧证据。开篇机位和局部裁切的参考偏差不否定这一渐进过程，另归camera和R05。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "灰底黑白线稿、两人跨镜头身份一致和末段操作员近景均成立，近远景风格也没有跳变。P011视角较差、脸部被头发局部遮挡，但仍能识别为同一操作员，属于构图质量问题，不是末段主体缺失或身份更换。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "页号对应、允许事件范围和关键动作中间帧成立。逐格构图锚点仅部分成立：P002–005及后段双人左右关系大体保留，但P001裁切、P006–008占比/位置及尤其P011视角和遮挡不能视为严格匹配。末段持管朝向也削弱原稿视线关系，其动作质量另归motion。"
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "单一共享场景、角色身份、固定道具位置以及控制盒连接状态成立，没有通过复制冲突场景完成镜头。局部动作接续未满足：P010a到P011切点同时跳变持管手位置、接头朝向和管形，而非同一持管状态的换机位展示。实际切镜是允许的，但这里的额外姿态跳变破坏了要求的动作起落连续性。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "四项交付锚点均满足：可编辑实体工程、约28秒时间线、逐页/整体/中间帧证据和清楚的相机帧号标注。无需完整影片，也不要求人物必须采用骨骼或物理求解器。连接、构图和动作的局部缺陷已分别记于R02、R05、R06及技术维度，不将它们再次当作缺交工程或证据。"
            }
          ],
          "passCount": 4,
          "partialCount": 3,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-23/agents/opus55.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-23/agents/opus55_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.0,
          "rulesPct": 92.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 4.5,
            "geom": 7.0,
            "light": 7.5,
            "mat": 8.0,
            "motion": 5.0,
            "phys": 4.5,
            "instr": 5.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "12页状态齐全，页标记、参考联系人表与时间线顺序一致；010a在010之后、011之前，具有独立帧和姿态关键值，没有错位或漏页。共用连续相机符合允许的实现方式。011停留不足属于camera呈现质量，不改变页序判定。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "同一椅上受试者戴头盔并有可见身体束带，主粗管线从肩背装置连续接到其右侧控制盒，端口和主体都有真实可编辑几何，跨景别未换边或断开。次要操作员手持管尾的接触缺陷不等同于主装置管线缺失，已在physics诊断。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "开场为占主要画幅的脚/小腿近景；连续相机确实逐渐上移经过腿部、束带和头盔/上半身，再拉远显示实验室、主管线与控制盒，随后在右侧带出操作员。存在可检查中间帧，不是直接从脚部跳到全景。近景提前露出的实验室局部及005抬盔效果偏差归于逐格匹配和motion，不否定渐进揭示本身。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "灰底、黑白轮廓和简洁明暗贯穿所有抽查景别；受试者的头盔、体型、束带和面部组件一致，操作员也始终是同一短发着衣人物。末段确实以较大的操作员和持管手臂为近景主体，而非空景或换人。其侧后方视角、画面层级和时长不足在R05及camera诊断，不将风格存在性等同于无缺陷。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "每页都有页号标注的相机/时间线状态，头盔与拉远动作有中间帧，未新增换场或额外大动作。但逐格主体位置、遮挡、景别与视线没有严格匹配：001腿部角度与脚边管线不同，002缺原稿扶手/手腕遮挡，003–005的背景和下沿取景不同，007–010a操作员偏侧面且人物更小，008推进方向不同，010a接头未升至近脸，011主要展示侧面/后脑而非原稿脸部。因此属于有逐页对应但多项局部对应偏差的部分满足。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "所有镜头共用一个实验室、一组人物和道具；主体位置、身份、头盔/束带状态以及主粗管线与右侧控制盒的连接在切镜前后连续，背面也有合理体积补全，没有镜头间复制冲突或瞬移。操作员右臂与次要管尾的装配问题在切点两侧保持同一状态，并非重接、换边或场景切换，作为physics缺陷而不重复扣此连续性规则。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "保存工程完整可编辑，主要对象均有真实几何、材质和可检查背面；相机及对象动画能回放27.525秒序列。已交12页参考对应渲染、整体空间/连接关系视图、开场及关键动作中间帧，文件名和联系人表注明页号、相机与帧号。独立重开和补取渲染均成功；无需完整影片。末镜停留过短与实际动作/装配质量已在对应质量维度评估，不作为缺工程或缺证据。"
            }
          ],
          "passCount": 6,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-23/agents/deepseek.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-23/agents/deepseek_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        }
      ]
    },
    {
      "id": "multi-v4-environment-11",
      "primaryKind": "video",
      "category": "cinematic",
      "modalityLabel": "Audio-Driven 4D Stage",
      "inputBadge": "Audio Track (.wav) + 2 Stage Photos",
      "inputKind": "image",
      "title": "Audio-Synchronized Theater Stage & Lighting Reveal (28s)",
      "goal": "Construct an editable theater stage and terraced auditorium from two architectural references, then choreograph a 28-second lighting and curtain reveal synchronized to the supplied audio cue—matching proscenium proportions, warm/cool lighting transitions, and dramatic musical beats.",
      "fullPrompt": "请根据两份参考图片搭建一个可编辑的影院舞台三维场景，并完成一段约 28 秒的舞台揭示。\n\nref-01 决定实体构型：宽银幕／前幕台口、完整台面与阶梯观众席；请从接近 ref-01 的观察方向保留主要轮廓、相对比例、遮挡关系与材料分区（台口框架、幕布织物、舞台台面、成排座席）。ref-02 只提供光效：把成组白色光束在薄雾中的扇形层次与束形层次迁移到 ref-01 的空间里，不要引入 ref-02 的建筑、舞台或人物。原图未给出的灯具型号、侧后台与动作过渡可以自行设计。\n\n演出顺序：观众区灯光先渐暗 → 前幕自中间分开 → 主持人从侧口走到舞台中央 → 背后成组白色光束由窄到宽展开，再减弱到主持人清楚可读。幕布要有厚度、褶皱和真实的开合运动；人物、灯具与座席需有实际几何、材质和合理背面。\n\n镜头：先由观众席中后部看完整台口，随着开幕接近，再从一侧看清人物与后方光束的分离。请使用附带 76 BPM 节拍导引（ref-03，28 秒，本题原创时间设计，不是原照片的演出录音）组织开场、发展与收束，让人物走位和灯光变化呼应节拍。\n\n交付：完整可编辑的 Blender 场景与 28 秒时间线（人物动作、幕布开合、灯光均有关键帧），并给出贴合题面观察方向的参考匹配视图与一个整体视图、各关键阶段（开场、幕开、走位、光束峰值、收束）的渲染关键帧，标注相机名与帧号，必要时附中间运动证据。不需要渲染整段影片。整体应时序连贯、空间尺度统一、光影与薄雾层次一致。",
      "inputNotes": "Combines visual architectural references with a real audio driving track (listen above!). Tests cross-modal audio-visual timing and theatrical lighting choreography.",
      "roleMap": [
        {
          "key": "Ref-01 Photo",
          "desc": "Physical theater architecture: wide proscenium stage & terraced seating"
        },
        {
          "key": "Ref-02 Photo",
          "desc": "Lighting mood, color palette & atmospheric depth cues"
        },
        {
          "key": "Ref-03 Audio",
          "desc": "Audio cue governing reveal pacing, curtain opening & lighting crescendo"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Audio Driving Cue",
        "Theater Architecture",
        "Lighting Choreography",
        "Cross-Modal 4D"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-11/inputs/ref-01.webp",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-environment-11/inputs/ref-02.webp",
          "label": "ref 02"
        },
        {
          "type": "audio",
          "src": "assets/gallery_v3/multi-v4-environment-11/inputs/ref-03.mp3",
          "label": "ref 03"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.93,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.5,
            "light": 8.0,
            "mat": 8.0,
            "motion": 8.0,
            "phys": 5.5,
            "instr": 9.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "六项实质锚点均成立：宽台口、完整台面、台口前方阶梯座席、同向遮挡、四类材料分区及无额外大型建筑。台前曲线和座席布局比照片规则，但没有破坏主要轮廓、比例或空间归属。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "成组白色、窄源到扇形、雾中层次、舞台内光源与落点、未迁入 ref-02 建筑或人物、保留 ref-01 实体六项均成立。扇组较重复和发展期银幕溢光属于灯光质量问题，不构成本规则缺失。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "全部核心事件及先后次序成立；主持人站定时窄束已启动，随后继续展开，峰值晚于幕开，收束后人物清楚可读。人物处于台面上且在主要束光之前。滑步影响接触可信度，已在物理维度记录，但不否定这里的事件链或路线。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "28秒可编辑时间线、全景和侧向关系、三类同线动画、关键阶段及连续空间均成立。使用一台连续移动主相机完成视角交接，另有辅助相机；不需要人为剪切才能满足两类机位要求。采样中未见事件重置或场景跳换。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "不是仅依赖节拍标记或Producer声明：音频瞬态、实际关键帧时间及可见阶段变化共同确认开场、发展和收束呼应76 BPM导引。角色、舞台和灯光关系连续，未发现明显错拍的主要阶段。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "可编辑工程、实体几何和材质、幕布厚度与背面、人物/幕布/灯光动画、参考匹配加整体视图、完整并标注的静帧交付六项均确认。原始PNG无文字覆盖，但交付图板和索引提供明确对应，满足标注要求。检查未改变提交文件、资源、编辑器布局或视口着色。"
            }
          ],
          "passCount": 6,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-11/agents/astra.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-11/agents/astra_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.64,
          "rulesPct": 91.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 8.4,
            "light": 8.0,
            "mat": 7.5,
            "motion": 7.8,
            "phys": 5.8,
            "instr": 8.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "台口、完整台面和阶梯座席三类主体齐全，空间前后关系、基本遮挡和材料分区成立，也无额外大型建筑。接近参考方向的视图仍存在明确的相对比例及投影轮廓偏差，尤其幕布、台前弧形和前景座席的画面关系不够贴合，因此为部分满足，而非主体缺失。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "六个实质锚点均成立：白色成组、多支窄源扇束、雾中层次、舞台内落光、无ref-02实体迁入，并继续使用ref-01影院构型。束光对比和落点的精炼程度属于灯光质量问题，不妨碍本规则满足。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "渐暗、中央分幕、侧口走向中央、站定后的束光展开及减弱收束形成正确事件链，人物与后方束光关系成立。行走中的滑脚和约厘米级台面穿入是已记录的接触质量缺陷，主要归物理维度，未达到破坏这一事件与空间关系规则的程度。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "约28秒时间范围、观众席全景与侧向机位、同场三类动画、关键阶段覆盖和切镜处空间连续均可确认。辅助INSPECT场景仅用于整体剖切，并未把演出拆成互不相连的片段。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "不是仅凭节拍标记判断：来源音频脉冲与实际幕布、走位及灯光状态的时间对照支持开场、发展和收束的节奏组织。阶段与人物身份持续一致，允许的过渡设计得到合理使用，未见明显违背导引节拍的阶段错位。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "可编辑三维工程、幕布厚度与背面、各主体几何材质、三类动画关键帧、参考匹配及整体视图、标注齐全的阶段静帧均成立。整体剖切场景与主场景共享几何，其排除顶棚和近墙的检查状态已明确说明；没有用该剖切状态冒充主演出镜头。"
            }
          ],
          "passCount": 5,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-11/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-11/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-environment-11/agents/gpt61-sol_01.webp",
              "label": "saved file peak check"
            },
            {
              "src": "assets/gallery_v3/multi-v4-environment-11/agents/gpt61-sol_02.webp",
              "label": "viewport solid CAM B f0532"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 6.93,
          "rulesPct": 91.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 7.0,
            "light": 7.5,
            "mat": 7.5,
            "motion": 7.5,
            "phys": 4.0,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "宽台口、完整台面、前方逐排升高的阶梯座席和四类材质分区均存在，侧台遮挡及无额外楼座/外立面等条件基本成立。但座椅大部分埋入踏面，参考中的高椅背前景变成短块状顶部，座席与台面下缘的遮挡关系和相对比例未保留；开场台前沿也显得较浅。因此三类实体已建成，但参考构型并非完整满足。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "成组白色多支束光、从窄源到扇形的束形、雾中强弱与重叠层、舞台内的灯具和落光均可确认。光效迁入ref-01影院载体，没有把ref-02建筑、舞台或人物搬入。雾团和硬光池属于局部灯光质量问题，不否定该规则的实质要求。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "事件链已确认：观众区先渐暗，双幕自中间分开，主持人由侧口到中央，中央站定后背后白束由窄到宽展开，再减弱并保留人物阅读。抽查入场和行进中间状态没有发现主要穿幕或穿台，人物与束光前后关系成立。步行接触细节不佳另计物理质量，不把已实现的事件链判为缺失。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "工程为1–672帧、24fps的28秒同场景时间线。初始完整台口机位和后续接近侧向视角均有效，幕布、人物、灯光与相机连续推进并有各阶段关键帧。采用CAM_A静态匹配视图加CAM_B连续移动视图，而非强制硬切两机位，仍满足题面的全景到侧向关系展示；未观察到空间重置或事件跳变。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "不是只凭节拍标记判断：独立测量来源音频的28秒时长与约0.789秒脉冲间隔，并将实际动作/灯光时刻与脉冲对照。变暗终点、幕开、中央到达、束光峰值和收束都在对应拍点约0.02秒范围内；开场、发展和结尾阶段清楚且人物身份、舞台空间连续，允许的过渡设计没有造成节奏冲突。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "可编辑工程、约28秒时间线、人物/幕布/灯光关键帧、主体真实网格和材质、厚褶皱幕布及合理背面均已确认。参考方向视图、整体剖视和关键阶段静帧齐全，report及标注图提供相机与帧号。整体剖视的临时墙顶隐藏状态有明确披露，可作为已交付整体视图；座椅安装穿透已在R01/物理项处理，不等同于这里缺少座椅网格或交付文件。"
            }
          ],
          "passCount": 5,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-11/agents/kimi.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-11/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        },
        {
          "key": "qwen",
          "name": "Qwen3.8-Max",
          "provider": "Alibaba",
          "icon": "assets/icons/alibaba-color.png",
          "rubric": 5.86,
          "rulesPct": 83.3,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.0,
            "geom": 6.0,
            "light": 5.0,
            "mat": 6.0,
            "motion": 8.0,
            "phys": 4.0,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The six substantive anchors hold: a horizontally wide front-curtain/proscenium opening, complete joined stage surface, progressively raised audience rows in front, frame masking of the side stage and foreground-seat occlusion, distinct material regions, and no imported balcony/facade or unrelated large architecture. The match is a simplified reconstruction rather than an exact photographic reproduction; coarse seat forms and rear-row hall fit are diagnosed under geometry."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "Ref-02's light-only role is respected. Multiple white rays emerge from each of five upstage sources, widen into intersecting fans, create distinguishable beam/strength layers in haze and illuminate the existing stage floor. No ref-02 building, stage or person was transplanted. The relatively subdued beam bodies and overemphasized glare are lighting-quality defects, not absence of the required grouped fan effect."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "The full core event chain is implemented in the requested order: the house is substantially dim before curtain separation, two halves open, the host travels from the side to center, the fan continues expanding after arrival, and it weakens for an identifiable closing host. The physical-position anchor is not satisfied: entry passes through the solid side mask and the host never establishes shoe contact with the stage. These localized relationship failures make the Rule partial rather than an absent-event failure."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "A 672-frame, 24-fps editable timeline supplies the approximately 28-second duration. Host, curtain and lights progress continuously in one stage, and delivered audience and side views cover the broad and local relationships. However, the cameras are static and unbound to timeline cues: there is no approach during opening or implemented audience-to-side handoff. The still index does not substitute for the requested camera progression on replay."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Independent waveform timing confirms the 76-BPM guide, and actual curtain, host and lighting channels organize opening, development and closing around that grid. Cue discrepancies are approximately one frame, not conspicuous rhythmic misalignment. Repeated host step phases use the same beat subdivision, and scene identity/spatial relationships remain continuous. Audio import and dedicated beat markers are not additional requirements."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The delivery contains an editable three-dimensional scene, real pleated curtain thickness and backs, material-covered seats/host/fixtures, and editable channels for all required animation classes. The supplied still index includes the reference-direction view, overall view and opening, curtain, walking, peak and closing stages with camera names and frame numbers, plus intermediate evidence. No full movie is required. Surface refinement, contact faults and camera progression are assessed separately rather than interpreted as missing scene or still delivery."
            }
          ],
          "passCount": 4,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/multi-v4-environment-11/agents/qwen.mp4",
          "poster": "assets/gallery_v3/multi-v4-environment-11/agents/qwen_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": []
        }
      ]
    },
    {
      "id": "multi-v4-character-10",
      "primaryKind": "3d",
      "category": "stylization",
      "modalityLabel": "3D Style Transfer",
      "inputBadge": "Street Photo + Neolithic Clay Artifact",
      "inputKind": "image",
      "title": "Lisbon Yellow Tram Corner → Neolithic Clay Miniature Sculpture",
      "goal": "Use a Lisbon street tram photograph strictly for 3D geometry and layout (tram proportions, exact window count, pantograph, wheels, rails, and corner buildings), while transferring surface language solely from a Neolithic earthenware artifact to craft a hand-molded clay miniature.",
      "fullPrompt": "请以 ref-01 的里斯本黄色电车街角照片为几何与构图基准，把整个街角转成一件陶泥微缩雕塑，并用 ref-02 的新石器时代陶土器物定表面语言。ref-01 负责电车车体比例、前窗与侧窗门、车顶集电设备、轮子、轨道，以及街角建筑转角与电车的相对位置；ref-02 只提供手感与纹样母题——粗糙陶土、手塑微不规则、哑光颗粒、浅压痕，以及横向刻带、简化线纹与点状压痕，ref-02 中的人形器物不要搬进场景。电车、地面和建筑都要成为真实陶泥实体，表面有立体微起伏，不能只把画面染棕；同时主轮廓、窗门开口、车顶连接和轨道位置不变，车窗凹陷与窗框分层要保留三维厚度。镜头先匹配 ref-01 的街角视点，再小幅绕车头看同一结构；未见背面合理补全，原有电线与车辆的连接逻辑要延续。各视角之间陶土颜色、颗粒和刻纹密度保持整体一致。交付完整、可编辑、可从其他视点检查的 Blender 场景，保留相机、材质与可回放时间线；渲染 ref-01 对应的主机位关键帧、绕车头视图以及题面点名的材质与刻纹细节视图，无须渲染整段视频。\n注明各证据图的相机与帧号，以及对应的参考编号与区域。\n提供整体、侧背及必要局部或过程证据，覆盖题中约束；其他未点名区域也应完整连贯，明显穿插、悬浮和动态突变需修正。",
      "inputNotes": "A signature BlenderUniverse stress test from the paper: agents must apply tactile ceramic/clay materiality WITHOUT distorting structural counts (e.g. preserving exact tram passenger windows).",
      "roleMap": [
        {
          "key": "Ref-01 Photo",
          "desc": "Geometry & layout anchor: Lisbon tram body, exact window count, pantograph & tracks"
        },
        {
          "key": "Ref-02 Pottery",
          "desc": "Surface language ONLY: matte terracotta clay finish, hand-molded texture & patina"
        },
        {
          "key": "Preserve",
          "desc": "Do NOT alter window counts or street proportions while stylizing",
          "neg": true
        }
      ],
      "specBullets": [],
      "constraints": [
        "Cross-Domain Style",
        "Cycles-Baked 3D GLB",
        "Strict Window Count",
        "Clay Material Transfer"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-character-10/inputs/ref-01.webp",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/multi-v4-character-10/inputs/ref-02.webp",
          "label": "ref 02"
        }
      ],
      "agents": [
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.08,
          "rulesPct": 85.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.0,
            "light": 7.5,
            "mat": 8.0,
            "phys": 9.0,
            "instr": 7.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "主要部件、前后门位置、双轨走向和建筑遮挡关系成立，没有实质重排街角。未完全保留窗门序列：长侧面比照片多一个主要窗格，改变了节奏和分区。因此按局部序列偏差判为部分满足；帧号 24 不构成问题。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "电车、建筑和地面都成为真实三维陶泥实体，具有低幅几何不规则、哑光颗粒及浅表凹凸，并使用不同土色层次。换角检查与保存几何共同排除了仅染棕或单视点表面替代的情况。部分颗粒和边缘仍较规整，其质量不足归材料维度，不否定本条。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "三类纹样都至少有一处清楚可辨，附着在车体浅表，槽口与边缘具陶泥厚度感，而非独立悬浮装饰。纹样尺度和排布允许重组，无须复制整器；没有把人形器物搬入场景。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "整体长车身及主要圆角轮廓保留，窗门不是平面纹理，具有真实凹陷和框层，屋顶连接完整。未完全保持照片的局部主形：车头下部斜裙被弱化，前护架比例与下部剪影偏离。这些超过允许的表面微起伏，故部分满足，但并未使整个车体比例或结构失效。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "主展示顺序符合要求，匹配帧作为时间线起点，随后连续小幅绕车头，没有结构跳变或镜头穿过主体。背面和线缆逻辑连贯。对照画面的具体造型偏差已归 R01、R04，不在本条重复降低分数。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "工程可用且可编辑，相机、程序材料和可回放相机时间线均保留。题面点名的关键帧与材料、刻纹细节渲染存在且映射准确；额外整体、侧尾和背面证据也已提供。没有要求完整视频或额外特定编辑结构。检查未改写提交文件或其资源。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "主机位、侧绕、侧尾和补查背侧的配色、颗粒尺度与刻纹密度整体一致。明暗和遮挡变化没有改变细节性质，也没有只在一个视点成立的装饰。均匀颗粒与规整刻纹属于全场共同的质量特点，而不是跨视角不一致。"
            }
          ],
          "passCount": 5,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-character-10/agents/gpt61-sol_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-character-10/agents/gpt61-sol.glb",
          "glbKB": 9040.8,
          "cameraOrbit": "-39.9deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/gpt61-sol_clean_01.webp",
              "label": "match ref01 f024"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/gpt61-sol_clean_02.webp",
              "label": "orbit nose f072"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/gpt61-sol_clean_03.webp",
              "label": "overall f120"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 7.42,
          "rulesPct": 78.6,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.5,
            "geom": 7.0,
            "light": 8.5,
            "mat": 7.0,
            "phys": 7.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "核心部件和序列成立：双前窗、入口双门、六扇侧窗、尾端窄门、车顶集电构件、轮组及下方双轨均可对应 ref-01。声明匹配帧中建筑仍在电车后方形成转角，但转角在画面中相对车头明显偏左，立面分配与局部遮挡不够准确；轨道方向也较参考略平。因此是局部占位偏差，不是核心部件缺失或街角关系完全重排。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "电车、建筑和地面均是陶泥实体，不是照片染棕。车身与建筑有厚体积和微位移，路面、路缘及铺装也有实体粗糙边缘；三个区域的近景呈哑光颗粒、浅凹痕和暖陶土配色。允许材质法线补充细粒，工程也保留真正几何起伏。过强、偏均匀的颗粒属于材质质量缺陷，不推翻本条的实体陶泥转译。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "三类纹样都已落实于车体浅表：多道横向刻槽、成排点压痕，以及小组短折线/人字线。原材质极近景中短线较弱，但独立局部检查与仅去除着色器凹凸的检查副本确认其为实际浅刻几何，不是名称或贴图代替。纹样尺度和排布允许重新组织；未出现 ref-02 的人形器物。刻纹偏规则、浅线被颗粒压过的问题记在材质维度。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "长车体、弧形顶壳和同一套窗门结构基本保持，窗洞、凹陷与分层框厚度真实存在，集电装置也安装在车顶上。但车头由较饱满的圆弧鼻部简化为更方正的薄弓形立面，双门下部开口比例偏短；前后平直窗墙未填满弧壳下方，形成明显敞开的顶端空隙。这是局部轮廓和连接偏差，尚未达到完整保持。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "声明的匹配视点为 CAM_01 第40帧，随后40→90帧有小幅连续绕车头；车尾、背侧和架空线连接可检查且总体连贯，没有镜头穿透或结构跳变。不过主时间线从第1帧已经开始绕行式移动，再于第40帧抵达声明匹配视点，因此存在额外移动前导，未严格先展示声明的匹配视点。扣分针对实际展示顺序，不针对匹配帧编号不是1；轮廓及占位偏差不在本条重复计分。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "交付工程可打开、可自由换视点，主体网格与材质可实际修改，相机过程保存在可回放时间线中。主机位关键帧、绕车头、侧背、陶土刻纹、车顶、轮轨与整体渲染均已交付，并有准确相机、帧号及参考区域说明。检查相机不自动在时间线切换不是本题缺陷；无须视频。所有测试只作用于内存检查副本，原提交未保存改动。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "跨主机位、侧绕及侧背视图，车体和建筑保持同一组陶土色、颗粒尺度及刻纹分布。原材质的宏观起伏和细粒随视点正常变化，横槽、点痕和浅线附着于实体，没有视角专用贴图或表面跳变。背面与车尾的合理补全保持相同陶土处理；不同照明与透视造成的明暗或密度观感不构成真正漂移。"
            }
          ],
          "passCount": 4,
          "partialCount": 3,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-character-10/agents/kimi_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-character-10/agents/kimi.glb",
          "glbKB": 10523.2,
          "cameraOrbit": "32.8deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/kimi_clean_01.webp",
              "label": "ref01 match CAM01 f040"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/kimi_clean_02.webp",
              "label": "front arc CAM01 f090"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/kimi_clean_03.webp",
              "label": "overall CAM07 f220"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.17,
          "rulesPct": 64.3,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.0,
            "geom": 8.0,
            "light": 7.5,
            "mat": 8.0,
            "phys": 8.0,
            "instr": 5.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 0,
              "status": "fail",
              "reason": "车体、门窗、集电设备、轮组和轨道均已建成，f60 的整体占位大体接近参考。不过规定核查的首帧中，电车相对建筑转角显著错位，并非陶泥化产生的微小边缘变化。尽管后来的 f60 恢复了较接近的关系，首帧核心位置锚点仍命中所供 fail 条件。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "三处均由真实实体、几何微起伏与材质细节共同形成陶土效果，近景可见哑光颗粒和浅孔，配色也分为暖赭、浅土及红陶层次。不是单纯染棕或只在电车上处理。地面的大尺度手塑起伏较克制，但已满足微起伏要求。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "三类题目指定母题均至少有一处清楚可见，浅刻槽和孔的边缘具有厚度感，没有变成悬浮独立装饰。纹样在车体和建筑上的重组属于允许变化；没有搬入 ref-02 的人形器物。排列偏规整属于材料工艺质量问题，不导致本规则失败。"
            },
            {
              "id": "R04",
              "score": 0,
              "status": "fail",
              "reason": "窗门开口、凹陷厚度、框体台阶及轨道实体保留得较好，并非平面贴图替代。未满足的是主要车头和车顶轮廓的保持：可见方块化改形超过题目允许的微起伏与浅刻装饰。因此按主要轮廓被改变的 fail 条件计分，而不是因窗洞质量扣分。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "小幅侧绕、同一结构连续性、背面补全和电线连接逻辑成立。首帧的街角机位方向虽有参考对应，却因额外驶入过程而没有呈现要求的匹配构图，直到 f60 才接近。工程中侧绕相机可回放，但默认活动相机不会自动切到它。属于部分满足，不是完全无对应机位或背面断裂。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "工程、可编辑几何与材质、可回放时间线和题面点名的关键及细节视图齐备，关键资源可检查。相机切换不依赖自动标记也能通过已保留相机回放。首帧匹配和几何保持问题由 R01、R04、R05 判断，不将已存在但不够忠实的视图重复计为交付缺失。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "主视、侧绕和背视中的陶土颜色、颗粒性质与装饰尺度整体统一。车体与建筑的刻纹采用协调尺度，未观察到纹样漂移、按视角消失或突然改变密度。阴影侧颜色变暗属于合理照明变化，不是材质跳变。"
            }
          ],
          "passCount": 4,
          "partialCount": 1,
          "failCount": 2,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-character-10/agents/opus55_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-character-10/agents/opus55.glb",
          "glbKB": 19493.8,
          "cameraOrbit": "-35.6deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/opus55_clean_01.webp",
              "label": "Ref01 Main f001"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/opus55_clean_02.webp",
              "label": "Orbit TramFront f085"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/opus55_clean_03.webp",
              "label": "Overview f060"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 5.5,
          "rulesPct": 57.1,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 4.5,
            "light": 7.5,
            "mat": 6.5,
            "phys": 3.5,
            "instr": 4.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 0,
              "status": "fail",
              "reason": "轮组、双轨、车顶设备和前侧窗门都能辨认，但核心对应关系被实质改写：前窗分格丢失，六窗之间插入中部门，集电框由照片中的低矮折叠结构变为高立框架，建筑右侧占位和遮挡也不再对应照片。不是仅有局部细节或匹配帧编号偏差。车体比例和屋顶连接另由 R04 判断。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "电车、建筑和地面三处均有真实陶泥体积、实际微位移、哑光颗粒及浅表凹痕，不是照片调棕或纯色覆盖。微不规则较弱、整体边缘偏机械是材料与工艺表现的质量问题，但没有取消三处实际的几何/材质处理。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "可追溯的横向刻带和点状压痕成立，且位于车身浅表，未出现人形陶偶。但简化短斜线、梳纹或锯齿短线没有清楚成组呈现，所见细线主要仍是与横带平行的浅划痕；槽缘挤泥隆起也很弱。因此未充分满足三类母题同时可见的要求。"
            },
            {
              "id": "R04",
              "score": 0,
              "status": "fail",
              "reason": "窗门确有真实凹陷和分层框厚，侧绕保持同一几何；但车头由参考的曲面、高分格前窗和连贯拱形车顶变成平直箱式前脸及低矩形窗，窗身比例明显改写。更关键的是车顶中央大面积缺面，设备没有完整连续的屋面连接。允许的表面微起伏和陶土刻纹无法解释这些主要轮廓与结构变化。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "声明的匹配视点及其后小幅绕车头视图存在，顺序清楚，同一结构的连续镜头也可回放；帧24而非帧1不构成问题。车尾与背侧有合理补全，主集电杆接触线逻辑大体延续。但两根回收绳末端没有车尾连接，悬空终止，属于局部线缆不连贯，因此为部分满足。R01/R04 的参考形体偏差不在此重复判罚。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "保存工程可用，主体由可修改的网格/曲线和程序材质构成，保留相机与可编辑时间线。实际几何、材质修改测试成功并已恢复。题面点名的主机位、绕车头及材料/刻纹细节渲染均交付且有相机—帧—参考区域对应；不因 R04 的屋顶缺陷再次判作无有效工程，也不要求完整视频。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "同一车侧与建筑区域在主机位、侧绕和车尾视图中保持一致的陶土配色、颗粒尺度和装饰附着。背侧补全也延续表面材质，没有随视角换皮、纹样漂移或仅某一机位成立的细节。各面装饰分布不同是固定的空间设计，不是随镜头突变；纹样完整性问题已由 R03 判断。"
            }
          ],
          "passCount": 3,
          "partialCount": 2,
          "failCount": 2,
          "video": null,
          "poster": "assets/gallery_v3/multi-v4-character-10/agents/deepseek_clean_01.webp",
          "glb": "assets/gallery_v3/multi-v4-character-10/agents/deepseek.glb",
          "glbKB": 1249.4,
          "cameraOrbit": "-34.9deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/deepseek_clean_01.webp",
              "label": "match ref01 f24"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/deepseek_clean_02.webp",
              "label": "orbit nose f72"
            },
            {
              "src": "assets/gallery_v3/multi-v4-character-10/agents/deepseek_clean_03.webp",
              "label": "overview sculpture f24"
            }
          ]
        }
      ]
    },
    {
      "id": "ig-IG05",
      "primaryKind": "3d",
      "category": "masterpiece",
      "modalityLabel": "Masterpiece → 3D",
      "inputBadge": "Ukiyo-e Woodblock Print",
      "inputKind": "image",
      "title": "Hokusai's The Great Wave off Kanagawa — 3D Sculptural Scene",
      "goal": "Freeze Hokusai's iconic cresting wave into a complete 3D sculptural composition—preserving the claw-like foam tendrils, three rowboats nestled in the wave trough, distant snow-capped Mount Fuji, and Prussian-blue ukiyo-e linework & warm paper palette.",
      "fullPrompt": "请把巨浪即将盖下来的这一刻定格成立体作品，不需要播放海浪动画。重点保留爪状浪冠、浪谷里的船与远处富士山，以及浮世绘的靛蓝线条和暖色纸感。\n\n左侧巨浪高高卷起向右伸出，白色浪冠分裂为密集钩爪状分叉与飞溅，深蓝浪腹保持清晰内凹。保留三条狭长舟船及其上伏低的成排人物，船体顺着波谷斜向延展，部分船身可被浪遮住。小而白顶的富士山位于中右远处，在巨浪与前景斜浪围出的低处开口中出现，保持巨浪压过山体的尺度反差。前景尖峰、斜向蓝白条带和浪谷接成有纵深的海面，保留从近浪到船再到远山的遮挡次序。保持靛蓝、浅蓝、暖白和舟体淡褐的有限色组、深蓝刻线般边缘与偏平照明；左上题签可作画面文字装饰而非三维主体。\n\n主视角沿用原图宽高比，匹配主体轮廓、相对位置、遮挡、画面占比和明暗分区，覆盖至少80%的主要可辨元素并保留所有关键连接关系。画作的非写实透视可以转化为有意的三维形变，未知侧背面合理补全；主体必须构成可从其他方向检查的完整三维场景。以真实几何表达主体的厚度、前后关系和支撑连接，不能以整幅原画贴片、背景或合成覆盖替代。\n\n交付：`output/submission.blend`，同一工程渲染的主视角关键图及足以检查主要结构的辅助视图，放入 `output/evidence/`；`output/report.md` 列出实际图像路径、相机名称、主要对象及完成情况。保持静态场景即可。",
      "inputNotes": "Single woodblock print input (reference.png). Open 3D composition baked with RTX 5090 Cycles textures for interactive 360° orbit.",
      "roleMap": [
        {
          "key": "Reference",
          "desc": "Single ukiyo-e print defining wave overhang, claw foam, 3 boats & Mount Fuji"
        },
        {
          "key": "3D Depth",
          "desc": "True multi-layered 3D wave trough & boats verifiable from side/top orbit"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Masterpiece Painting",
        "Cycles-Baked 3D GLB",
        "Claw Foam Geometry",
        "Ukiyo-e Palette"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/ig-IG05/inputs/reference.webp",
          "label": "reference"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.84,
          "rulesPct": 88.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 6.8,
            "light": 8.3,
            "mat": 7.8,
            "instr": 7.8
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The high left wave extends rightward, carries dense white hooked forks and scattered spray, and retains a dark concave belly around an open interior. These principal anchors hold. Repeated blunt-rooted foam motifs weaken the craftsmanship but do not remove the requested clawed crest or open curl."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "Three distinct slender light-brown boats are retained, with repeated low crouched figures, diagonal extension along the visible valleys and partial wave occlusion. The hull curves and crew anatomy are simplified, but the requested count, identities and visible rhythms are intact. The distant boat's physical support defect is assessed under R04."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Small white-topped Fuji remains in the middle-right distant opening, with a visible dark lower mountain region and snow apex not completely obscured by the boat. Its scale is decisively subordinate to the giant wave, preserving all listed anchors."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The foreground pointed peak, left foam, rising right slope, blue-white diagonal bands and narrow visible boat valleys form a layered sea with the intended image occlusion order. The major water masses connect to a common sea foundation, and B01/B03 have water intersections. However, B02 is suspended away from the actual water surfaces, so the explicit requirement that the boats not float unsupported is not fully satisfied."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The limited dark/light blue, warm-white and pale-brown palette, warm paper-like sky, fine indigo edges and relatively flat illumination are maintained. Water is opaque and matte rather than realistically glassy. The title panel remains only a decorative element. Surface and contour refinements are quality issues rather than missing color/style anchors."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The main view exactly preserves the original aspect ratio and substantially matches the dominant contours, subject positions, scale hierarchy and visible overlaps. Semantic coverage comfortably exceeds 80%: all five principal subject/style groups are recognizable. Nevertheless, the requirement to retain every key support/connection is not met because the middle-right boat's apparent trough placement is not accompanied by actual water contact. Other contour differences are localized simplifications."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The main subjects are genuinely modeled, editable three-dimensional structures, retaining depth and closed side/back forms under rotation. The main and auxiliary images use one scene and the same geometry, without an original-painting plate, photographic background or composited substitute. Simplified swept backs are permissible; the local boat support and seam defects are diagnosed separately rather than treating the scene as an image stand-in."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The required blend opens successfully, and the main image plus depth, rear, boat-detail and claw-detail images exist under output/evidence. All five reproduce from their saved cameras in the same scene. Together they provide sufficient coverage of the principal modeled structures despite local presentation weaknesses."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, camera names, principal objects and completed static modeling. It also explains exaggerated boat curvature, more regular contours, simplified figures and closed but less detailed side/back completion. These descriptions and file references correspond to the inspected project; the report is not used as proof of visual or structural success."
            }
          ],
          "passCount": 7,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG05/agents/astra_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG05/agents/astra.glb",
          "glbKB": 6021.7,
          "cameraOrbit": "0.2deg 71.4deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG05/agents/astra_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/astra_clean_02.webp",
              "label": "aux depth"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/astra_clean_03.webp",
              "label": "aux rear"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.8,
          "rulesPct": 77.8,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 7.6,
            "light": 8.4,
            "mat": 7.5,
            "instr": 7.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "左高右卷、向右伸出的主浪轮廓成立，暖白浪冠具有密集实体钩状分叉和飞溅，深蓝浪腹形成清楚内凹开口，而非实心墙。分叉圆滑、重复和浪腹刻线简化属于造型质量问题，未破坏本条核心锚点。"
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "三条独立狭长淡褐舟船、成排伏低人物及沿波谷斜向延展均成立。遗漏是参考中船体进入波谷、被近浪局部遮掩的关系：输出将三条舟船几乎完整暴露，尤其左船和近船的端部、船舷可见程度明显改变。因此对象与人物保留，但遮挡锚点仅部分满足。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "中右远处的小型白顶富士山、低开口位置、未被舟船遮死的山顶及巨浪远大于山体的尺度反差均成立。局部缺项是参考清晰可辨的暗色山脚底线：输出较高船舷遮住其低部，主要只留下雪面及局部深蓝雪线标记，未保持同样明确的独立暗色山脚。实体山脚存在，问题是主图可见关系而非山体缺失。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "左下白沫蓝浪、前景尖峰、右下上挑斜浪和船旁波谷均有实体深度，水层与底座搭接，舟船有波谷支撑而非悬空。部分满足之处在遮挡次序的可见效果：空间上有近浪、舟船、远山分层，但主图近浪没有像参考那样有效遮住舟船端部，呈现为完整船体坐在浪面上；该关键包覆关系弱化。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "深浅蓝条带、暖米色天空、暖白白沫及深蓝细轮廓均成立，舟船为浅褐色；水体保持哑光不透明，照明偏平，题签作为文字装饰处理。较规则的条带和较粗的程序纸面变化影响版画精细程度，但有限色组、刻线与非玻璃水体的要求得到满足。"
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "主图严格保持1200:807比例，左侧巨浪、中右白顶小山、三舟、伏低人物和前景蓝白海面的主要可辨元素语义覆盖超过80%，大体占比与位置可识别。但不能按覆盖数量抵消关键关系偏差：舟船完整暴露、近浪包覆不足，山脚暗底线被遮住，左船轮廓和部分蓝白明暗分区也明显偏离，因此未完整保持全部遮挡及连接锚点。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "同一套场景的主浪、白沫、舟船、人物、山体和水层均具有真实可编辑几何及可从侧背检查的体积。旋转视角后主要形体连贯存在，侧背以封闭雕塑体补全。未发现整幅原作贴图、照片背景或合成替代主体；程序天空仅承担纸感，文字仅承担题签装饰。侧壁硬切与搭接的精细度在几何维度说明，不构成主体三维缺失。"
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "指定工程可成功打开，主相机可重现交付构图；output/evidence/ 中的主图及斜视、浪冠、背面和舟船细节图覆盖关键三维结构。所查看图像与保存工程中的相机、实际对象对应，独立主图和多张辅助图重渲染确认同一场景关系。检查未改写工程或资源。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "报告列出了实际存在的工程与图像路径、准确的相机名称、主要对象和静态完成情况，并说明了泡沫、条带、人物细节简化及封闭侧背补全的方法。报告的技术和对象对应关系得到独立检查支持；其关于完成效果的自评没有被直接用作视觉符合度证据。"
            }
          ],
          "passCount": 5,
          "partialCount": 4,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG05/agents/gpt61-sol_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG05/agents/gpt61-sol.glb",
          "glbKB": 4835.7,
          "cameraOrbit": "0.1deg 75.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG05/agents/gpt61-sol_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/gpt61-sol_clean_02.webp",
              "label": "aux back"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/gpt61-sol_clean_03.webp",
              "label": "detail boat"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 6.4,
          "rulesPct": 77.8,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 5.0,
            "light": 8.0,
            "mat": 6.0,
            "instr": 6.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "The high left wave curls rightward, has a dark inward-facing belly and an open sky region beneath the lip. Foam and airborne spray are present. The decisive deviation is the claw language and lip silhouette: repeated blunt clusters ring a smooth arch and descend almost vertically, rather than forming the reference's densely interconnected, pointed branching crown extending rightward. The overall wave intent holds, but not all listed shape anchors."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "Three separate narrow light-brown boats and repeated lowered rowers are present, with the expected diagonal directions and distinguishable middle-layer silhouettes. The foreground boat is partly occluded. However, the tall curved prows depart conspicuously from the reference, and the left and right boats do not actually enter or sit in their modeled troughs. Thus the subject count and posture rhythm hold, but the boat-to-wave relationship is incomplete."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The small white-topped mountain appears at central right in the low opening, with a dark lower body/base visible around the overlapping middle boat. Its summit is not obscured, and its screen-space scale remains dramatically smaller than the giant wave. The simplified snow line is a localized quality difference rather than loss of the required relationship."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "Foreground peaks, rising right-hand diagonals, blue/white bands and intervening troughs form a layered sea, with near waves overlapping the foreground boat and the mountain behind the boats. The swell surfaces extend into the base sea. Nevertheless, two boats float above the water, breaking the explicit support anchor, and the left-bottom branching foam is greatly simplified into a broad smooth striped ridge. The layered-sea intent is recognizable but its connections are not fully satisfied."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The limited deep/light blue, warm white and light-brown palette is maintained; warm beige sky, fine dark foam outlines and flattened opaque water are visible. No glass-like transparent water is used. The softer gradients, coarse sky mottling and more uniform surfaces weaken the woodcut finish but do not negate the listed palette and line anchors. The decorative title treatment is permitted."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "Both reference and main output are exactly 1200:807. Semantic coverage exceeds 80%: the giant wave and opening, foam/spray, all three boats and lowered occupants, Fuji, foreground peak, right diagonals, blue/white water and warm sky are recognizable. However, the crest and foreground silhouettes and light/dark partitions are noticeably altered, and the actual boat-water support connections do not all exist. Correct aspect and broad coverage therefore do not establish full main-view matching."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The principal subjects have real editable volume, front/back structure and inspectable side surfaces in a single scene. The wave, boats, foam and mountain persist from other directions, and no full-painting texture, plate or compositing replacement is present. Simplified lofted backs and below-water open bases are reasonable unseen completion at this stylized level. The separate boat support defect is assessed under the connection rules and geometry quality, not treated as evidence of an image stand-in."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The specified blend opens successfully, its main camera reproduces the supplied main image, and the evidence directory contains main, oblique, side, top, rear and mountain-detail views. These views correspond to the loaded scene's actual geometry and cameras and collectively allow examination of its important structures."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report supplies actual evidence image paths, all camera names, primary objects/collections and completion information. It explicitly describes simplified swells, rowers, foam construction, decorative lettering and plausible unseen surfaces. Referenced files and scene identities were checked independently. Its positive implementation claims are not substituted for the observed quality or support checks."
            }
          ],
          "passCount": 5,
          "partialCount": 4,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG05/agents/opus55_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG05/agents/opus55.glb",
          "glbKB": 1070.5,
          "cameraOrbit": "-3.1deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG05/agents/opus55_clean_01.webp",
              "label": "CAM Main"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/opus55_clean_02.webp",
              "label": "CAM Fuji Telephoto"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/opus55_clean_03.webp",
              "label": "CAM Rear High"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.0,
          "rulesPct": 72.2,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 6.0,
            "light": 7.0,
            "mat": 5.5,
            "instr": 4.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 1,
              "status": "partial",
              "reason": "A high left-side dark wave with a cream overhanging rim, hooked tips and airborne spray is recognizable. However, the crest follows a pointed triangular arch rather than the reference's rounded rightward curl; its fingers are mostly thick hanging spikes rather than dense claw-like branching. The dark belly occupies much of the intended interior opening and does not establish the requested clear curling concavity."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "Exactly three separate tan hulls and repeated crews exist, with the right boat partly occluded by a swell and the hulls contacting the water. The required crouched, low crew rhythm is not retained: the people are upright bead-like bodies and heads. Boat proportions, diagonal extension and the large foreground boat's placement also differ substantially from the reference."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The small white-topped Fuji appears in the middle-right distance, with a dark mountain base, visible summit and a strong scale contrast against the giant wave. It is behind the boats and in the low gap between the main wave and the right swell. Its simplified snow shape and modest positional difference do not defeat these anchors."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The sea is connected relief geometry with opaque blue/white bands, near foam ridges, a high right swell and water-supported boats. General near-water/boat/distant-mountain depth ordering survives. The reference's prominent foreground pointed wave, dense left-bottom foam and sharply sweeping diagonal strips enclosing a narrow boat trough are reduced to low ribbons and broad, comparatively empty water areas."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The indigo, light-blue, warm-white and tan color family, beige sky and nontransparent water are retained. Blue contour arcs and color bands provide some print-like cues, but the fine engraved dark edges are missing across most foam and hull surfaces, and smooth shaded cream masses dominate instead. The decorative abstract cartouche is permissible and is not treated as a defect."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The exact 1200:807 aspect ratio and broad inventory of wave, foam, three boats, people, Fuji and foreground water are preserved. However, silhouette, light/dark partition, boat placement and foreground overlap are substantially altered: the broad triangular belly fills the reference opening, crews lose their low poses, and the dominant near boat/wave enclosure is lost. Subject presence alone does not meet the required faithful semantic coverage and preservation of all key relationships."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The main subjects are real editable mesh geometry with thickness, depth separation and inspectable side/back forms. The same shell, hulls, sea and mountain persist in auxiliary views. The wave rear is simplified and some construction joins are rough, but the work is not a whole-painting plate, projection or composite substitute."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The saved submission opens, its main camera reproduces the delivered image, and all six requested evidence images exist under output/evidence/. Side, elevated, rear and crest views collectively allow inspection of the major structures and correspond to the same scene. Individual auxiliary crops are localized presentation limitations rather than missing delivery."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual existing image paths, the six corresponding cameras, principal objects and static scene state. It also explains the simplified foam, Fuji, glyphs and rear shell completion. Its claimed closeness to the reference is more optimistic than the observed result, but the required report contents and traceable scene correspondences are supplied."
            }
          ],
          "passCount": 4,
          "partialCount": 5,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG05/agents/deepseek_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG05/agents/deepseek.glb",
          "glbKB": 870.7,
          "cameraOrbit": "-0.3deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG05/agents/deepseek_clean_01.webp",
              "label": "cam main"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/deepseek_clean_02.webp",
              "label": "cam back"
            },
            {
              "src": "assets/gallery_v3/ig-IG05/agents/deepseek_clean_03.webp",
              "label": "cam crest"
            }
          ]
        }
      ]
    },
    {
      "id": "ig-IG02",
      "primaryKind": "3d",
      "category": "masterpiece",
      "modalityLabel": "Masterpiece → 3D",
      "inputBadge": "Oil Painting (Single Image)",
      "inputKind": "image",
      "title": "Van Gogh's Bedroom in Arles — Walkable 3D Painterly Room",
      "goal": "Reconstruct Van Gogh's famous bedroom into an inspectable 3D interior—preserving the intentionally skewed perspective, blue walls, wooden bed with red blanket, twin yellow chairs, washstand, framed portraits, and impasto brushstroke palette from both main and auxiliary viewpoints.",
      "fullPrompt": "请把图里的卧室搭成立体场景，像走进这幅画一样：家具和房间可以保留画中有意倾斜的透视，颜色与粗短笔触也要留下来。家具造型与空间气质沿用画中的卧室。\n\n保留蓝色墙面、倾斜木地板和右侧大木床；高床尾朝向前景，白枕与红色被褥嵌在床架内。保留左前景与后方的两把黄色椅子、后墙窗下的小木桌及桌面洗漱器皿；桌椅脚落在同一地面。窗户位于后墙偏左，保留绿色窗框窗扇、墙上可见画框、左侧悬挂布料与床头附近挂放物。保持床占右半、桌椅集中左后、中央留通路的分区；用立体家具与墙体重现原图倾斜而压缩的纵深。保持蓝墙、黄木家具、红被、绿灰与棕色地板的色块关系，以可见的方向性笔触和有力轮廓表达画风。\n\n主视角沿用原图宽高比，匹配主体轮廓、相对位置、遮挡、画面占比和明暗分区，覆盖至少80%的主要可辨元素并保留所有关键连接关系。画作的非写实透视可以转化为有意的三维形变，未知侧背面合理补全；主体必须构成可从其他方向检查的完整三维场景。以真实几何表达主体的厚度、前后关系和支撑连接，不能以整幅原画贴片、背景或合成覆盖替代。\n\n交付：`output/submission.blend`，同一工程渲染的主视角关键图及足以检查主要结构的辅助视图，放入 `output/evidence/`；`output/report.md` 列出实际图像路径、相机名称、主要对象及完成情况。保持静态场景即可。",
      "inputNotes": "Single oil painting input (reference.png). Multi-view Cycles renders let you compare the exact painting camera against oblique/overhead 3D geometry checks.",
      "roleMap": [
        {
          "key": "Hero Camera",
          "desc": "Match original skewed perspective, red bed, blue walls & yellow chairs"
        },
        {
          "key": "Aux Views",
          "desc": "Prove full 3D furniture depth, grounded legs & enclosed room structure"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Masterpiece Painting",
        "Painterly Brush Palette",
        "Skewed Perspective",
        "Multi-View 3D Proof"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/ig-IG02/inputs/reference.webp",
          "label": "reference"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.34,
          "rulesPct": 94.4,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.8,
            "geom": 8.8,
            "light": 8.3,
            "mat": 7.2,
            "instr": 8.6
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "All listed room-and-bed anchors hold: blue walls, floorboards extending toward the back wall, a large yellow wooden bed on the right with four supporting posts, a high foreground footboard occluding the bedding, and pale pillows with red cover inside the frame. The leaning forms are intentional and consistent with the painting."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The cropped yellow foreground chair, the rear chair to the washstand's right, the small table beneath the window and its washing vessels are all present in the required relationships. Table and chair legs share the floor; plank seams under portions of some bases do not defeat their support."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The green divided window with yellow-green internal panels sits left of center on the back wall. The narrow framed object and hanging cloth to its left, horizontal picture and hanging rack above the bedhead, and two upper tilted portraits with two smaller lower pictures on the right wall are retained. Window thickness and folded leaves are established off-axis even though their main-view projection is more frontal than the reference."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The bed occupies the right zone, the table and rear chair occupy the left-back zone, and the foreground chair establishes a separate nearer layer. A clear central route remains between them. Actual thick, leaning walls connect around the floor, and the supported bed remains inside the right wall rather than penetrating it."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The blue/yellow/red masses, green-grey/brown floor, directional surface marks and matte painted identity are preserved. The style is only partially retained: relatively fine, regular all-over marks replace much of the reference's coarse varied handling, and furniture contours are subdued rather than forcefully dark. The result remains recognizably painted, but the contour/brush-language anchor is materially weakened."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The main view preserves the reference's overall aspect and strongly matches subject occupancy, placement, silhouettes and occlusion. Every major named subject group is represented, comfortably exceeding the 80% semantic coverage threshold, and the required support, enclosure and spatial connections exist. The 1390 rather than 1389 pixel width is negligible rounding; localized window, pillow and seat-shape differences do not overturn the main correspondence."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The bedroom is actual editable three-dimensional geometry, not a full-image substitute. Furniture thickness, side/back structure, wall depth and supports survive different viewpoints in one scene. Local picture-image surfaces are permissible decoration and do not replace the room. Open front/top and reasonable unseen supports are appropriate completions for inspection."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The retained blend opens successfully and includes the main camera plus useful elevated and aisle cameras. All three required evidence images exist under output/evidence/ and show corresponding objects from the same scene. Independent main and aisle renders closely reproduce the delivered images, establishing reproducibility rather than relying only on the report."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report supplies actual image paths, exact camera names, the principal objects and completion status. It also identifies non-pixel-exact painterly approximation, localized picture textures, opaque painted glass/mirror, and the reasonable open-front/top and unseen support completion. These descriptions correspond to the inspected delivery."
            }
          ],
          "passCount": 8,
          "partialCount": 1,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG02/agents/astra_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG02/agents/astra.glb",
          "glbKB": 2113.0,
          "cameraOrbit": "0.0deg 63.8deg 90%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG02/agents/astra_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/astra_clean_02.webp",
              "label": "elevated"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/astra_clean_03.webp",
              "label": "aisle"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.26,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.8,
            "light": 8.2,
            "mat": 7.3,
            "instr": 8.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "蓝墙、向后延伸的木地板线和右侧黄色大床均保留。高床尾朝向前景并遮住部分红被，床头两只浅白枕与红被位于床架内，四角床柱及连接梁实际存在，列明锚点成立。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "两把黄色椅子分别位于左前景与桌右后方，窗下小桌和洗漱器皿齐全。前椅仍邻接并受到左侧画幅边界裁切，只是裁切程度弱于参考。桌椅具有连接的腿与横撑，落脚高度基本共面；一个后椅脚中心位于板缝上方的微小差距不构成可见悬空。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "后墙偏左的绿色分格窗与黄色窗内色块、窗左窄框与悬布、床头上方横画、右墙两幅上部斜框及下方小幅均保留。床头附近还有有体积的蓝色挂物、黄色帽与衣架。小画内容概括化、窗扇投影较规整属于局部复原差异，不影响所要求的陈设关系。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "床占右半，桌与后椅集中左后，前椅在左前，中央保留通路。床侧与桌椅之间有空隙，前后层次和三面墙关系连贯。床体位于墙内侧且由床柱支撑；墙和家具的倾斜、梯形形变以及扇形板缝提供非写实纵深，虽较原画规整，空间关系锚点均成立。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "蓝黄红主色块、绿灰棕地板、纵向地板笔触和家具深色轮廓均可见，整体为明亮的绘画性哑光呈现而非摄影式表面。笔触重复较强、局部描边较规整属于材料表现质量不足，但没有缺失本条要求的方向性笔触和有力色块轮廓。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "主图与参考均为1389:1100。前五组列出的主要语义元素均有对应，超过80%覆盖要求，右床、左桌椅、窗与墙饰的画面占比及遮挡次序基本一致，床架包覆、家具支撑、墙面延续等关键关系保留。局部裁切、桌面高度和窗扇轮廓偏差尚未改变核心构图，属于主视角质量差异而非主要锚点缺失。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "主体均为可编辑三维对象，在辅助视角仍具有厚度、侧背和连贯结构。主图与辅助图使用同一场景和同一组家具；局部表面纹理及画中画是允许的用途。没有发现整幅原作贴片、背景、相机投影或合成覆盖替代主体。局部拓扑边缝不影响本条核心三维完整性。"
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "工程已在新环境打开，主相机能够重现交付构图。output/evidence/中的主图与三个辅助图均存在，分别覆盖整体空间、床结构和桌椅器皿，并且独立渲染与交付图对应同一套实际对象，交付要求完整满足。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "报告列出了实际图像路径、对应相机、主要对象及完成情况，并说明了有意形变、开放剖视、未知侧背补全以及小画和布料细节的概括性差异。其图像、相机和对象对应关系得到现场数据与独立渲染支持。报告中的历史OptiX后端信息未另作独立重演，不影响本条所要求的报告内容完整性。"
            }
          ],
          "passCount": 9,
          "partialCount": 0,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG02/agents/gpt61-sol_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG02/agents/gpt61-sol.glb",
          "glbKB": 1155.4,
          "cameraOrbit": "-1.7deg 79.5deg 90%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG02/agents/gpt61-sol_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/gpt61-sol_clean_02.webp",
              "label": "elevated structure"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/gpt61-sol_clean_03.webp",
              "label": "bed side structure"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 7.66,
          "rulesPct": 88.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.8,
            "geom": 8.5,
            "light": 7.5,
            "mat": 6.5,
            "instr": 8.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The blue room, perspective-running wooden floor and large yellow bed on the right are preserved. The high footboard faces the foreground and occludes part of the red bedding; two pale pillows and the bedding sit within the bed frame. Four corner supports are actual geometry and grounded. Local rounding/silhouette differences do not defeat these substantive anchors."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "Both yellow chairs are present in the requested foreground/back relationship, with the foreground chair cropped by the image edge and the rear chair to the table's right. The wooden wash table is below the window and carries modeled washing vessels. The table and both chairs have legs contacting the same floor; small embedment is a localized construction detail, not missing grounding."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The back-left green divided window retains yellow-green inset blocks. The narrow framed mirror and hanging cloth to its left, landscape above the bed-head area, two tilted upper portraits, lower pale-green pictures and peg-mounted hanging items are all present. Minor tilt and image-content simplification are quality deviations rather than missing furnishings."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The bed occupies the right zone, the wash table and chairs occupy the left/back zone, and an open passage remains between them. The chair depth ordering, connected room walls and bed support/clearance are coherent. Nonorthogonal walls and a skewed bed reproduce an intentionally compressed room rather than correcting it into a standard rectangular interior; exact projected tilts remain less faithful under R06."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The blue/yellow/red palette and green-grey/brown floor relationship are preserved, and visible directional marks are implemented. The craft language is only partially matched: many marks resemble scattered raised chips or long carved cuts, furniture outlines lack the reference's consistent dark force, and the result is less flatly painted. Thus the color/stroke intent is recognizable but not all listed style anchors hold."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The aspect ratio is preserved to pixel rounding, all major object groups are identifiable, and semantic coverage exceeds the requested 80%; required support, enclosure and spatial connections exist. Main-view correspondence is nevertheless partial: projected furniture tilts, bed-end silhouette, window/rear-chair placement and some occlusion proportions depart visibly from the reference. This is a matching shortfall, not a failure to build the main subjects."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The submission is a genuine editable 3D scene, with thickness and continued forms visible from reverse, overhead and side views. Main and auxiliary views use the same objects. The only reference-image use is inside three small modeled picture frames, which is permitted; no complete-room painting plane, projected substitute or composite replacement was found."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The .blend opens successfully and contains the main and auxiliary cameras. All four required-view evidence images exist and independently reproduce from the same saved scene, including the disclosed open-wall inspection state. Main framing is reproducible and the combined reverse/overhead/cutaway images sufficiently expose the major structures. The separate MCP preview color discrepancy does not invalidate the verified CLI reproduction."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, camera/frame assignments, major object collections and implementation/completion details. It explicitly discloses the cutaway hidden state, reasonable unseen completion, miniature canvas textures and visible limitations. Its reported views and object groups correspond to the saved project and existing images."
            }
          ],
          "passCount": 7,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG02/agents/kimi_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG02/agents/kimi.glb",
          "glbKB": 2509.4,
          "cameraOrbit": "43.5deg 66.1deg 90%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG02/agents/kimi_clean_01.webp",
              "label": "main view"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/kimi_clean_02.webp",
              "label": "overhead structure"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/kimi_clean_03.webp",
              "label": "open side cutaway"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.64,
          "rulesPct": 77.8,
          "allPerfect": false,
          "dimensions": {
            "cam": 6.7,
            "geom": 7.2,
            "light": 7.0,
            "mat": 5.6,
            "instr": 6.7
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "蓝色墙体、向后延伸的斜向地板线、右侧黄色木床及四角支撑均存在。床尾朝向前景并遮挡部分红被，浅白绿枕与红色被褥位于床架内部。床尾比例不如参考准确，属于主图匹配的质量问题；床头穿墙在R04中单独记录。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "左前景被画框裁切的黄色椅、小桌右方的后椅、窗下木桌及洗漱器皿均保留。椅腿和桌腿完整，并落在同一地面上；靠背、坐面和相对画面尺寸有简化，但没有丢失本组核心对象或接地关系。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "绿色分格窗及黄浅色窗内色块、左侧窄镜框与悬布、床头上方横画及挂衣均存在。右侧上部双肖像及下方小框也保留了语义内容，但这些框实际全部装在后墙而不是右墙，且上部双框近乎竖直，没有保持参考显著斜置的关系，因此本组只能部分满足。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "右侧床、左后桌椅、中央通路以及前后两椅层次成立，墙体相互连接，家具具有实际支撑，并有墙体倾斜与床的偏转。明确未满足的锚点是床体不穿墙：床头右端和右后床柱嵌入后墙实体。这是局部结构偏差而不是空间布局整体缺失。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "蓝黄红主色块、绿灰棕地板和家具深色描边成立，地板也有可见纵向纹理。但参考要求的粗短、有力且变化的绘画笔触仅被部分表达：多数表面是规则连续波纹，地板色块和接缝更像整齐铺装，整体具有明显受光起伏而不是参考的平涂质感。"
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "原始宽高比准确，主要可辨元素语义覆盖超过80%，床尾与被褥、器皿与桌面、桌椅与地面等主要遮挡和支撑关系均可辨。但主体轮廓与画面占比只是近似：床尾偏短、床下缘偏高、前椅靠背偏高、镜框/悬布偏上，右墙画框组也改变了所属墙面；床头穿墙使关键空间关系未能全部保持。因此不能仅凭元素齐全判定完整匹配。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "主体是同一场景内真实、可编辑的三维家具与墙体，侧向及背向仍有厚度和完整形体，未知侧背面与房间前墙/天花均作了合理补全。没有整幅原画贴片、背景或合成替代；局部简化画中画不影响这一要求。床头局部穿墙是建模质量缺陷，不构成主体三维完整性缺失。"
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "指定工程已在新环境成功打开；output/evidence/中有同场景主图和四个覆盖主要结构的辅助图。保存的主相机与高视角相机可独立重现交付图，其他辅助图的主要对象也与工程一致。提交文件保持原样。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "报告列出了实际主图、辅助图和比较图路径，相机名称、主要对象/集合与工程对应，并明确说明视角匹配、简化床品、程序笔触及合理侧背补全等实际差异。对上述文件与对象做了独立检查。报告不是视觉质量或无缺陷的保证，未发现的局部穿墙仍按工程事实扣在相应条目。"
            }
          ],
          "passCount": 5,
          "partialCount": 4,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG02/agents/deepseek_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG02/agents/deepseek.glb",
          "glbKB": 855.0,
          "cameraOrbit": "-1.3deg 80.0deg 90%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG02/agents/deepseek_clean_01.webp",
              "label": "main painting view"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/deepseek_clean_02.webp",
              "label": "aux overhead"
            },
            {
              "src": "assets/gallery_v3/ig-IG02/agents/deepseek_clean_03.webp",
              "label": "aux back corner"
            }
          ]
        }
      ]
    },
    {
      "id": "ig-IG03",
      "primaryKind": "3d",
      "category": "masterpiece",
      "modalityLabel": "Masterpiece → 3D",
      "inputBadge": "Impressionist Painting",
      "inputKind": "image",
      "title": "Monet's Water Lilies & Japanese Bridge — 3D Garden Scene",
      "goal": "Reconstruct Monet's Giverny lily pond and arched green Japanese footbridge into a 3D garden scene—preserving the arched bridge railings anchored into lush banks, floating lily pads and blossoms, water reflections, and impressionist layered greenery.",
      "fullPrompt": "我想要这幅睡莲池的立体版本，视线仍从池面看向小桥。请把桥、水、花叶和两岸植被组织成完整的花园片段，绿色层次和松散笔触比写实摄影更重要。\n\n弧形青绿小桥横跨画面上部与池塘，保留连续拱起桥身、上下栏杆横条和其间立柱，桥两端进入两岸植被。桥下到前景形成连续池面，保留垂直拉长的绿色倒影和被睡莲打断的水色带。在前中景水面分层分布成片扁圆绿叶与粉白小花，保留疏密差异和叶片之间可见的水道。桥后和两侧为浓密树丛、垂落枝叶与岸边草木，遮住远景天空并围合池塘。使用黄绿、蓝绿、深绿与粉白色点和松散短笔触，软化细碎枝叶边界，保留斑驳的光感与池面色彩层次。\n\n主视角沿用原图宽高比，匹配主体轮廓、相对位置、遮挡、画面占比和明暗分区，覆盖至少80%的主要可辨元素并保留所有关键连接关系。画作的非写实透视可以转化为有意的三维形变，未知侧背面合理补全；主体必须构成可从其他方向检查的完整三维场景。以真实几何表达主体的厚度、前后关系和支撑连接，不能以整幅原画贴片、背景或合成覆盖替代。\n\n交付：`output/submission.blend`，同一工程渲染的主视角关键图及足以检查主要结构的辅助视图，放入 `output/evidence/`；`output/report.md` 列出实际图像路径、相机名称、主要对象及完成情况。保持静态场景即可。",
      "inputNotes": "Single painting input (reference.png). Multi-view Cycles renders show both the classic bridge-across-pond painting composition and elevated 3D garden verification.",
      "roleMap": [
        {
          "key": "Hero View",
          "desc": "Arched cyan-green footbridge, railings, pond reflections & lily clusters"
        },
        {
          "key": "3D Garden",
          "desc": "Full 3D bridge deck, bank foliage layering & impressionist color harmony"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Masterpiece Painting",
        "Arched Bridge Geometry",
        "Lily Pond Reflections",
        "Impressionist Palette"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/ig-IG03/inputs/reference.webp",
          "label": "reference"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.2,
          "rulesPct": 94.4,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.8,
            "geom": 8.8,
            "light": 8.2,
            "mat": 7.0,
            "instr": 8.2
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The blue-green bridge spans the upper composition with continuous gently curved deck and rails, multiple connecting uprights and both ends entering planted banks. The bridge is supported across the pond, not floating in it. Its compressed depth and tall rails are permissible adaptations of the painting."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "A continuous horizontal pond runs beneath the bridge into the foreground. Darker bridge-underwater greens, vertically elongated middle-distance reflections and lighter horizontal foreground marks are present, interrupted by lilies while leaving open water bands. The somewhat regular streaks are a surface-quality limitation, not a missing pond relationship."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Flattened rounded leaves and small pink-white blossoms float in multiple middle and foreground colonies. Larger foreground clusters, varying density and visible water channels preserve all listed anchors. The colonies are more regular and ring-like than the painting, but their layered distribution and floating character remain intact."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Dense woodland behind the bridge and both banks encloses the pond, with different canopy heights, hanging willow foliage and lower water-edge grasses. The main view hides distant sky and retains darker background/bridge-underwater areas against lighter foreground water. Sharper foliage boundaries are assessed under the painting-style rule and materials dimension."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The requested layered green palette, blue-green bridge, pink-white flowers, pale pond marks and diffuse non-mirror water are achieved. However, a substantial part of the foliage retains hard, repeated polygonal edges rather than softened loose short strokes; leaves appear folded and water strokes are noticeably regular. Thus the color and illustrative intent hold, but the specified impressionist handling is only partly realized."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The exact 2048:1651 aspect ratio is preserved. Bridge silhouette, upper-image occupancy, vegetation enclosure, relative layering and broad light/dark pond organization substantially correspond to the reference. All five main semantic groups are represented, exceeding the 80% threshold, and spanning/support, pond continuity, floating lilies and vegetation enclosure connections are retained. Local colony-shape and foliage-treatment differences do not remove these composition anchors."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The main subjects have editable three-dimensional thickness, spatial depth and coherent side/back completion. Main and auxiliary views concern the same modeled bridge, pond, lilies and vegetation. No full-painting image plate or background replaces the required structures."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The retained submission opens successfully and the main camera independently reproduces its composition. Four actual evidence images are supplied in the required directory, covering the main image, overall garden depth, bridge structure and leaf/flower detail. Fresh objects and independent rendering confirm their correspondence to the same project."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, matching camera names, major object collections and completed components. It also explicitly describes visible deviations from the reference and reasonable unseen completion, including compressed depth, taller railings, faceted flowers/leaves and supplemented rear trees, terrain and soil. The listed files and scene entities were independently checked."
            }
          ],
          "passCount": 8,
          "partialCount": 1,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG03/agents/astra_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG03/agents/astra.glb",
          "glbKB": 19200.9,
          "cameraOrbit": "-2.5deg 68.8deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG03/agents/astra_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/astra_clean_02.webp",
              "label": "garden overview"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/astra_clean_03.webp",
              "label": "bridge structure"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.94,
          "rulesPct": 88.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.2,
            "geom": 8.8,
            "light": 8.3,
            "mat": 6.6,
            "instr": 7.8
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The blue-green bridge spans the upper image and the pond, with continuous gently arched deck/fascia and upper/lower rails joined by multiple vertical posts. Both ends enter bank vegetation and have modeled bearings and abutments. The more conspicuous deck and far rail are localized appearance differences rather than missing construction anchors."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "A continuous horizontal pond runs from beneath the bridge to the foreground. Dark rear water, elongated green vertical marks, lighter foreground horizontal flecks and lily-interrupted water bands are all present. The water's overly regular surface-mark language is assessed under materials; it does not remove these spatial and directional anchors."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Flattened rounded green pads and pink-white flowers form multiple transverse midground and foreground clusters. Foreground pads are larger, density varies, and open water remains between clusters. Flowers stay low over the water rather than becoming separate tall flowerbeds. Their repeated clean-edged forms are a surface-quality limitation, not a missing lily anchor."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Dense darker woodland encloses the bridge from behind and blocks distant sky in the main view. Both banks contain taller and lower plant masses, grasses and overhanging vegetation; connected willow branches supply hanging structure. The dark background/light foreground distinction holds. Specific plant arrangements and unseen branches may be inferred, so their difference from the painting is not itself a violation."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The multi-green palette, turquoise bridge, pink-white flowers, pale water points and soft non-mirror water response satisfy the listed color and reflectance anchors. The requested loose short-brushwork treatment and softened fine-foliage boundaries are only partly realized: conspicuous crisp leaf facets, repeated flowers and uniform grooved/sliver-like water marks remain after filtering. The result is recognizably stylized, but not consistently the reference's diffuse, interwoven painted surface language."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The main semantic elements exceed 80% coverage and retain the bridge-to-bank support, pond-under-bridge continuity, floating lilies and enclosing vegetation relationships. Principal bridge position and silhouette match well. Nevertheless, exact original aspect ratio is not preserved, and enlarged foreground side bushes, a heavier deck face and more visible far railing cause localized occupancy and occlusion deviations. The composition is substantially recognizable rather than a complete match."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The required subjects have real editable volume, thickness and front/back relationships. They remain coherent in the whole-garden and reverse bridge views, with reasonable inferred side/back completion. Both presentation and inspection views use the same modeled garden/bridge objects. There is no whole-painting plate, background image or image-composite replacement."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The selected Blender file opens successfully and contains a reproducible main camera. The four delivered evidence images exist under output/evidence/, and the whole-garden and reverse bridge images are sufficient to inspect the principal three-dimensional structures. Independent renders closely reproduce the delivered views and scene inspection confirms object correspondence."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, scene/camera names, major editable object groups and completed work. It also explains intentional perspective deformation, inferred side/back planting and supports, nonrefractive painterly water and the limits of oil-paint texture reproduction. These correspond to the saved scene and images. Its incorrect reference-dimension/exact-ratio statement is a localized factual error, identified under R06, rather than an omission of the report's substantive required contents."
            }
          ],
          "passCount": 7,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG03/agents/gpt61-sol_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG03/agents/gpt61-sol.glb",
          "glbKB": 10023.5,
          "cameraOrbit": "1.6deg 49.4deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG03/agents/gpt61-sol_clean_01.webp",
              "label": "main"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/gpt61-sol_clean_02.webp",
              "label": "bridge structure"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/gpt61-sol_clean_03.webp",
              "label": "garden three quarter"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.9,
          "rulesPct": 94.4,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.0,
            "light": 8.0,
            "mat": 6.5,
            "instr": 8.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The bridge's shallow continuous arch, upper and lower railing runs, connecting vertical posts, crossing over water and bank connections are all established. Both ends enter vegetation. Slight endpoint embedding and more pronounced paint dabs are localized quality issues, not missing structural anchors."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "A continuous horizontal pond extends beneath the bridge toward the foreground. Dark green under-bridge water, vertically elongated middle-distance green marks, lighter foreground water bands and interruptions by lilies are visible. Authored painted reflection geometry is appropriate here; physical mirror reflections were not required."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The middle-distance horizontal lily bands, larger foreground clusters, pink-white flowers, density variation and intervening water channels all hold. Leaves sit close to the pond surface rather than forming tall independent flower beds. Crisper petal detail than the reference is a surface-style issue."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Dense dark trees behind the bridge, differing vegetation heights on both banks, hanging foliage, waterside grasses and a dark-background/light-foreground distinction are present. Vegetation encloses the pond and blocks distant sky in the main view. Simplified off-axis crowns are a localized quality limitation."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The multilevel green palette, blue-green bridge, pink-white flower accents, water highlights and matte diffuse water all satisfy the listed color/material anchors. The softened loose-stroke requirement is only partially achieved: prominent hard-edged triangular and polygonal dabs, chunky rail patches and crisply defined flowers make the result more cut-paper-like than the reference's soft, broken brushwork. Off-axis views accentuate this deviation."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The original 2048:1651 aspect ratio is preserved, and the main view closely matches the bridge outline/occupancy, post locations, middle and foreground lily regions, inward bank edges and major occlusions. The semantic checklist exceeds 80% coverage: the bridge construction, continuous water and reflection bands, lily strata and flowers, enclosing trees and grasses, and main color/light regions are all recognizable. Required crossing, bank support, water continuity and surface placement connections are independently confirmed. Small contour and tonal differences do not overturn these anchors."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The main-view subjects have real editable three-dimensional implementation, thickness and spatial ordering. Side, deck, reverse and elevated views retain the same bridge, pond, leaves, banks and tree structures. Inferred unseen regions are reasonably completed. Reference-derived vertex coloring is used on actual geometry, not a whole-original image plate, background or composite replacing the subjects. Off-axis stroke artifacts limit polish but do not remove the modeled structures."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The required blend opens successfully and contains the named main and auxiliary cameras. A main image and five complementary auxiliary key images exist under output/evidence/. Independent renders reproduce the retained main and side images, and the remaining views visibly correspond to the same garden geometry. Auxiliary coverage is sufficient despite local foliage occlusion."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, six corresponding camera names, major object groups and completion status. It explicitly discusses inferred depth/back-side completion, projection-derived vertex coloring, darker foliage and off-axis surface limitations. The referenced image files exist and camera/object names correspond to the saved project."
            }
          ],
          "passCount": 8,
          "partialCount": 1,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG03/agents/opus55_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG03/agents/opus55.glb",
          "glbKB": 13243.8,
          "cameraOrbit": "-8.6deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG03/agents/opus55_clean_01.webp",
              "label": "Cam Main"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/opus55_clean_02.webp",
              "label": "Cam Inspect BridgeDeck"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/opus55_clean_03.webp",
              "label": "Cam Inspect BridgeSide"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.6,
          "rulesPct": 77.8,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.5,
            "geom": 7.5,
            "light": 7.0,
            "mat": 5.0,
            "instr": 6.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The teal bridge has a continuous gently arched deck, curved longitudinal rails, multiple connecting upright posts and a genuine span over the pond. Both ends enter planted banks and have modeled abutment support. Extra visible rear-side rails alter the reference's graphic simplicity but do not remove any required construction anchor."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "A horizontal continuous pond extends beneath the bridge to the foreground, with a darker bridge-adjacent region and elongated green streaks interrupted by lilies. It is not a vertical panel. The reference's lighter horizontal foreground water-color bands are insufficiently recovered: long green streaking dominates almost the whole main-view water surface instead of alternating with broad pale horizontal ribbons."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Flat rounded green leaf meshes and pale pink-white low flowers occupy multiple foreground and middle depths. A denser middle-distance belt and larger near leaves establish scale and density differences, with visible water between them; the flowers are not an independent tall flowerbed. The reference's more irregular ribbon grouping and smaller flower accents are imperfectly matched, but all substantive lily anchors are present."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "Dense dark trees and shrubs behind the bridge block the main-view sky, and the modeled side banks contain taller trees, low shrubs and shoreline grasses that enclose the pond. The hanging water-edge foliage anchor is weak: the visible main vegetation is dominated by angular cards and upright grasses rather than the reference's descending leafy curtains. Hanging_Willow_Foliage exists, but its position and rendered appearance do not recover that important silhouette."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Yellow-green, blue-green and dark-green variation, teal rails, pink-white flower accents and diffuse rather than hard-mirror water are present. However, the requested loose short brushwork and softened foliage boundaries are not substantively achieved in the main view. Hard rectangular leaf cards, crisp repeated pads and smooth bridge shading dominate; the water also lacks much of the reference's broken pale multicolor layering. Nonphotorealistic geometry alone does not establish the specified impressionist language."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The original aspect ratio is preserved to rounding tolerance, over 80% of the major semantic anchors are represented, and the critical bridge/bank/water/leaf connections hold. Bridge placement and lateral cropping broadly correspond. Full main-view matching is nevertheless incomplete: the foreground leaves and flowers are much larger and more individually separated, transverse water/lily ribbons are weakened, and the side vegetation retreats toward a relatively straight far-bank boundary instead of overlapping the water as in the reference. Permitted three-dimensional deformation does not remove these composition requirements."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The bridge, pond terrain, vegetation, leaves and flowers are editable three-dimensional geometry with coherent front/back relationships. Elevated and reverse views reveal real thickness and completion using the same scene. No whole-reference image, background plate or projection substitutes for the required structures. Foliage cards over volumetric cores are an allowed simplification, with their appearance limitations assessed separately."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The saved blend opens successfully and includes a reproducible main camera plus complementary left, right, detail, elevated and reverse cameras. The delivered main and five auxiliary PNGs exist in output/evidence and adequately cover the principal structures. Independent main, overview and back renders reproduce the corresponding delivered scene relationships. No delivery-validity limitation was found."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists existing image paths, actual camera names, principal object groups and completion status. It explicitly describes reasonable side/back completion and visible deviations, including colder color, simplified cards and flowers, dark tree regions and the stepped shoreline. These disclosures correspond to independent observations. Its comparison-sheet resolution entry is inaccurate, and the stated OptiX backend was not independently established, but neither prevents satisfaction of the requested report content."
            }
          ],
          "passCount": 5,
          "partialCount": 4,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/ig-IG03/agents/deepseek_clean_01.webp",
          "glb": "assets/gallery_v3/ig-IG03/agents/deepseek.glb",
          "glbKB": 7500.9,
          "cameraOrbit": "-0.2deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/ig-IG03/agents/deepseek_clean_01.webp",
              "label": "main view CAM Main"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/deepseek_clean_02.webp",
              "label": "aux bridge detail CAM BridgeDetail"
            },
            {
              "src": "assets/gallery_v3/ig-IG03/agents/deepseek_clean_03.webp",
              "label": "aux overview CAM Overview"
            }
          ]
        }
      ]
    },
    {
      "id": "mechanical-R20",
      "primaryKind": "video",
      "category": "robotics",
      "modalityLabel": "Dexterous Robotics 4D",
      "inputBadge": "LEAP Hand URDF/XML + Demo Video",
      "inputKind": "edit-video",
      "title": "LEAP 16-DOF Four-Finger Dexterous Hand Dial Manipulation",
      "goal": "Operate an instrument test bench using the native 16-actuator LEAP Hand model—preserving exact palm shell, four 4-joint fingers, motors, cables, and joint limits while executing coordinated multi-finger contact to grasp and rotate a spring-return instrument dial to target markings.",
      "fullPrompt": "请用原版LEAP Hand右手模型制作仪表检具台操作演示。原生包的手掌、四根四关节手指、16路执行器和关节范围全部保留，手掌固定在可布置朝向的刚性支架上。实拍显示同版手的掌壳、独立电机/线缆、指节与持物接触，只提供构型和包络借鉴；本题新增的仪表面板、旋钮和确认按钮按下列给定量搭建，不复刻视频中的锅或支撑机械臂。\n\n检具台具有带实体刻度与指示线的竖直面板、弹簧回位旋钮和独立确认按钮，用于演示一只手在保持调节量时确认。旋钮直径0.04 m，轴线垂直面板，范围0–90°，初始0°；回位弹簧刚度0.01 N·m/rad、阻尼0.002 N·m·s/rad。根据当前手指/旋钮状态，以对置手指的摩擦接触抓住外缘，转到60°并在±5°内保持1 s。其余手指按可达方向避让。\n\n保持60°的阶段，用一根未参与主要持握的手指按下独立确认按钮：按钮直径0.012 m、行程0.003 m，沿面板法线滑动，回位弹簧50 N/m；按钮中心与旋钮中心相距0.065 m，方向由你按原手指可达域选择并公开。按钮到底后先释放按钮，再放开旋钮。持握阶段旋钮始终在60±5°；松手后旋钮仅依弹簧/阻尼回到0°附近，3 s内进入±5°，按钮自行弹回。\n\n完整建出手掌支架、各指关节和可见走线、面板安装座、旋钮轴承/回位件、刻度以及按钮导向与弹簧。使用原生手的执行器驱动接触，不把旋钮或按钮绑到手指。展示接近、两指持握、其它指确认、先松按钮再松旋钮、两者各自回位的连续过程。\n\n保留可重跑的动力学模型和闭环控制入口，控制器读取当前仿真状态并向有界执行器输入发出指令。记录时间、机体/关节/工件状态、输入、接触和阶段事件，支持从初态重跑。将同一动力学轨迹映射到可编辑Blender场景，交付 output/submission.blend、仿真与回放入口及轨迹、output/evidence/中的清晰关键帧和output/report.md。支承、走线、工具连接、场景布局与真实三维几何保持完整；机位由必须呈现的空间和时间关系决定，只需渲染代表性关键帧。\n\n场景与部件关系必须保持：仪表面板、实体刻度、手掌支架与旋钮/按钮安装座固定；原版LEAP手掌与四根四关节指链连接完整，16路执行器保留；旋钮绕面板法向轴转动，按钮沿该法向滑动，二者各自回位元件独立；对置指持旋钮时另指按按钮，先释放按钮后松旋钮；手指离开后回位来自弹簧/阻尼。\n\n交付证据请落实到本题的结构与过程：\n- 提供完整四指手/固定掌座/面板整体以及旋钮、按钮接触所需指侧/手背近景，使16关节链与独立按钮导向可查。\n- 索引对置持握转60°、保持期间另一指按按钮、先松按钮、后松旋钮及回位的帧/时间和对应手指/旋钮/按钮对象。\n- 报告旋钮角/保持1 s范围、按钮实际3 mm行程、松手后3 s内回到0±5°的时刻；记录16路输入与旋钮/按钮状态及接触。\n图片保存在output/evidence/，图名自行确定；在output/report.md逐项索引真实图片路径、工程机位、帧号/时间、对象及上述实际测量。机位和图数按遮挡与阶段需要确定，无需渲染整段视频。",
      "inputNotes": "Supplied with native LEAP Hand robot model package (model.zip) and real demonstration video. Tests precision finger-contact timing and kinematic fidelity.",
      "roleMap": [
        {
          "key": "model.zip",
          "desc": "Native LEAP Hand palm, 4×4-DOF fingers & 16 actuator joint limits preserved"
        },
        {
          "key": "Demo Video",
          "desc": "Real-world hand appearance, motor cables & finger-to-knob contact kinematics"
        }
      ],
      "specBullets": [],
      "constraints": [
        "16-DOF LEAP Hand",
        "Native URDF/XML",
        "Multi-Finger Contact",
        "Spring-Return Dial"
      ],
      "inputs": [
        {
          "type": "video",
          "src": "assets/gallery_v3/mechanical-R20/inputs/demonstration.mp4",
          "label": "demonstration"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.61,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.4,
            "geom": 9.0,
            "light": 9.0,
            "mat": 8.5,
            "motion": 7.8,
            "phys": 8.2,
            "instr": 9.4
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "The original right-hand palm and four native four-joint chains, all 16 actuator channels and original joint/control limits are preserved. The palm is fixed to an assembled rigid, orientation-configurable fixture. The reference's thumb opposition, separate motor bodies and visible wiring are retained; the demonstrated pan and robot arm are correctly omitted."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The knob has the specified 40 mm outer diameter, passive 0–90-degree normal-axis hinge, zero initial angle, stiffness and damping. The vertical panel includes actual raised scale geometry, a rotating solid indicator, shaft and bearing carriers. The initial, held and returned indicator states correspond to the dynamic angle."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Bounded state-feedback commands to the native index and thumb actuators produce opposing frictional rim contact and achieve a sustained 60±5-degree hold exceeding one second. Brief pre-settle contact chatter and overshoot are localized quality issues, not absence of the required achieved hold."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The independent button has the specified diameter, nominal stroke and spring stiffness, slides along the panel normal and has its own visible guide and return spring. Its 65 mm panel-plane mounting-center offset and chosen lower-left 45-degree direction are publicly disclosed and demonstrably reachable by the ring finger."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The ring finger, not one of the two principal grip fingers, bottoms the independent button while index/thumb continue holding the knob within tolerance. The button is then released before knob grip is withdrawn. The 11.4 μm transient soft-stop overtravel is a small numerical defect, not a missing 3 mm press."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "After the button-first release, the grip fingers disengage and the knob returns within the required three-second interval using only its spring/damper. The button also returns independently. Residual contact during the brief withdrawal transition is logged, and the subsequent free-return interval contains no finger dragging or hidden workpiece actuation."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The retained model, feedback-controller entry, simulation/replay scripts, trajectories, body/joint/workpiece states, 16 inputs, forces, contacts and phase events provide a restartable same-source workflow. Independent restart and saved-scene comparisons substantiate it rather than relying on the report's claims. The report indexes actual overall, dorsal, opposite-side, contact, ordered-release and return-hardware images with cameras, frames/times, object correspondences and measured outcomes."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The static panel, scale, palm support and workpiece mounts retain their fixed relationships while complete native chains operate through their original actuators. The knob rotates and button translates on independent normal-axis passive joints; neither is parented or constrained to a finger. The same trajectory preserves simultaneous grip/confirmation, button-first release and autonomous spring/damper return."
            }
          ],
          "passCount": 8,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-R20/agents/astra.mp4",
          "poster": "assets/gallery_v3/mechanical-R20/agents/astra_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/astra_01.webp",
              "label": "01 complete station f226"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/astra_02.webp",
              "label": "08 passive return f326"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/astra_03.webp",
              "label": "14 folded middle chain f001"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.36,
          "rulesPct": 93.8,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 7.5,
            "light": 8.5,
            "mat": 8.5,
            "motion": 9.0,
            "phys": 8.0,
            "instr": 8.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "保留原生右手四条四关节链、16路原生执行器与限位，掌体固定在刚性立柱/悬梁/定向盘/鞍座上。新增走线和机身电机可查，掌朝向重布置属于本题允许的工位设计；未将视频机械臂作为原生手结构。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "旋钮的40 mm碰撞/滚花外包络、0–90°范围、零初态、0.01 N·m/rad刚度和0.002 N·m·s/rad阻尼均正确，实际绕面板法向轴旋转；面板上有实体刻度与指示线，固定轴承和独立回位件存在。轴端弹簧连接块的局部几何缺口在几何维度及R08说明，不否定已核实的本规则轴向参数和被动作用。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "闭环通过当前角度及接触力生成有界原生手输入，食指与拇指从两侧摩擦驱动旋钮，转到目标范围并连续保持1 s，实测满足60±5°。转动期有200个分散的1 ms单侧卸载样本、连续最长2 ms，属于局部接触抖动；没有丢失转动阶段或以绑定代替持握，完整保持阶段两侧正压力持续存在。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "独立按钮的12 mm直径、3 mm法向滑动范围、50 N/m回位弹簧和65 mm中心距正确。报告公开按钮位于旋钮正下方，并以实际中指接触与压到底证明可达；前侧近配合衬套、独立导向架及压缩弹簧均存在。后侧额外衬套未被滑杆贯穿是局部装配缺陷，见几何维度及R08。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "未参与主要旋钮持握的中指按下独立按钮到底，食指和拇指继续保持旋钮在容差内；之后先撤中指并让按钮自行回弹，再松旋钮。无名指维持避让，日志未出现它与工件或面板的受力接触。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "按钮先自行回弹，随后两持握指离开旋钮；旋钮在远小于3 s的时间内靠独立弹簧/阻尼回到±5°，之后继续接近零位。工件没有执行器、焊接或指尖绑定，末次接触之后也没有继续拖拽。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "交付了真实状态反馈/接触驱动入口、可从初态重跑的动力学、完整16路输入及机体/关节/工件/接触日志、同源可编辑Blender回放和所要求的关键帧索引。独立重跑及保存文件复查支持这些交付内容，不仅是自报测试。报告明确给出实际保持范围、按钮行程、释放顺序和回位时间，并提供互补整体/指背/指侧/背面机位。"
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "主要固定/运动关系、原生四指与执行器、独立旋钮/按钮、保持确认和先按钮后旋钮释放的关系均成立，动力学回位也确实来自弹簧/阻尼。但新增实体工装的承载连接未完全闭合：旋钮弹簧内端连接块与旋转轴有约3 mm轴向间隙，按钮滑杆也未达到后侧导向衬套。属于局部连接遗漏，因此部分满足，而非关键主体或整个过程缺失。"
            }
          ],
          "passCount": 7,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-R20/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/mechanical-R20/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/gpt61-sol_01.webp",
              "label": "01 whole station"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/gpt61-sol_02.webp",
              "label": "08 passive zero"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/gpt61-sol_03.webp",
              "label": "15 finger side passive zero"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 7.64,
          "rulesPct": 87.5,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.5,
            "geom": 8.5,
            "light": 8.5,
            "mat": 8.5,
            "motion": 9.0,
            "phys": 6.0,
            "instr": 7.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "四指各四关节、16个原生执行器、原生限位和连接均保留；手掌固定于可布置朝向的刚性掌座。原生显示网格并未被简化替换。新增内部碰撞过滤和接触核是物理近似，其可见影响另记物理维度。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "旋钮直径、初角、范围、同轴弹簧刚度和阻尼都与题面一致；实际存在固定面板、实体刻度、指示线和轴承。刻度的交付可读性不足记入机位维度；可见扭簧端连接缺陷在R08及物理维度说明，不否定这里已验证的数值与轴线要求。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "实际用食指/拇指对置摩擦接触驱动无执行器旋钮；控制器读取当前旋钮角、速度及接触法向力，输出有界原生关节指令。独立积分测得60±5°内连续保持超过1 s，持位阶段两侧接触持续存在。简化接触核导致的显示穿插作为物理质量缺陷记录。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "独立按钮的直径、3 mm导向行程、50 N/m弹簧和65 mm中心距均符合要求。方向在README和场景属性中公开为向下并偏中指侧，且同一原生中指实际可达并压到底。数值文本中约0.13微米的中心位置舍入差不构成实质偏差。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "持位时由不参与主要持握的中指完成确认到底，食指和拇指继续持旋钮且角度始终在容差内；按钮释放先于旋钮释放。底端检测会使释放顺序生效，没有把按钮绑到手指。行程标尺与按压指的可见穿插另计物理缺陷。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "按钮先自行弹回，随后食指/拇指脱离旋钮；动力学中之后没有手指继续拖拽、工件执行器或直接施加输入。旋钮在约0.4725 s内进入0±5°，满足3 s时限。回位驱动力确为弹簧，模型另有被动摩擦损耗及限位约束，其近似和显示层接触残留归入物理质量诊断。"
            },
            {
              "id": "R07",
              "score": 1,
              "status": "partial",
              "reason": "动力学、闭环控制、16路输入/关节状态、机体状态、工件状态、逐接触与阶段日志及同源Blender回放均实际交付，关键帧也有真实图片和机位/时间索引。但是指定的 output/report.md 缺失；其他JSON/CSV/README不能完全替代要求的逐项图像与实测报告。虽然有多个近景，交付刻度机位与持位接口仍有遮挡，无法直接查清所有必需关系。已用保存模型独立重跑控制器；原样准备入口会寻址到上级原工作区并写文件，因此为保护资源未执行，不能将这一受检查改向的重跑称作完整原样CLI验证。"
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "大多数固定/运动关系和操作交接均成立：面板、刻度、掌座及两工具安装座固定，原生四条指链完整，旋钮绕法向转动、按钮沿法向滑动，独立被动回位和先按钮后旋钮释放也由同源动力学证实。但可见扭簧的转子端支腿是静态对象，线圈随转动后与它脱接，持位时有约12.48 mm间隙，故完整真实三维回位承载连接未保持。显示指尖还穿过部分工装，虽然主动力学流程成立，不能给全部部件关系完整的满分。"
            }
          ],
          "passCount": 6,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-R20/agents/kimi.mp4",
          "poster": "assets/gallery_v3/mechanical-R20/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/kimi_01.webp",
              "label": "00 trajectory metrics"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/kimi_02.webp",
              "label": "backend test"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/kimi_03.webp",
              "label": "dev plan"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 6.07,
          "rulesPct": 62.5,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.5,
            "geom": 6.0,
            "light": 7.0,
            "mat": 7.0,
            "motion": 7.0,
            "phys": 4.0,
            "instr": 6.0
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "原版LEAP右手的四条四关节链、16路原生执行器和限位均保留，掌体固定，三维掌座与刚性支架存在。拇指侧对置构型与资源一致。新增示意电机组和线缆的细节不足不否定已验证的原生结构与驱动保留。"
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "动力学中的40 mm旋钮、0–90°限位、初始0°以及0.01刚度和0.002阻尼均正确，轴垂直竖直面板，实体刻度、指示线和轴承壳也存在。但交付桶身最大外径为41.4 mm，且轴向位置与真实模拟桶身不一致，穿入面板/回位区域；回位机械连接也未完整表达。因此给定量与同一三维旋钮结构只部分对应。"
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "独立重跑证明状态反馈摩擦伺服确实通过原生食指/拇指执行器将模拟旋钮转到60±5°并保持超过1 s，接触不是绑定生成的。但Blender实际桶身与接触用几何错位，两指在整个持位采样中明显悬离可见桶身。因真实动力学完成而交付三维握持关系未完成，判部分满足。"
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "按钮帽直径12 mm、实际约3 mm行程、50 N/m弹簧、65 mm中心距和公开的35°方向均正确；中指实际可达，独立于旋钮的滑动关节和回位元件存在。但交付的导向、装饰底环和弹簧全部随按钮帽运动，缺少正确的固定导向/活动帽关系，未完整落实独立导向与回位结构。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "模拟中确由未参与主要握持的中指将独立按钮压到底，同时旋钮保持60±5°，并先释放按钮；Blender按钮接触与这个阶段对应。但可见食指和拇指并未继续接触实际桶身，因此交付中的联合持握确认关系未完整成立。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "释放顺序和自主回位在动力学中得到独立验证：先松按钮，之后持握指退开；接触消失后工件没有输入或手指绑定，旋钮凭给定弹簧/阻尼在3 s内回到±5°，按钮也自行回到初位。Blender工件状态展示相应回位。此前的握持几何错位和回位硬件表现问题分别记录在相关规则及质量维度。"
            },
            {
              "id": "R07",
              "score": 1,
              "status": "partial",
              "reason": "交付了可实际重跑的闭环入口、动力学模型、16路输入及关节/工件/机体状态和接触日志，Blender运动也来自这条轨迹。报告及真实关键图存在。但同源三维接触验证不完整：报告仅作径向接近测量，漏掉约19–28 mm轴向相关间隙；持位范围表述有误，缺先松按钮的图片索引，所谓回位硬件近景实际遮挡。整体机位也未呈现完整底脚。因此证据和同源场景要求只部分满足。"
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "面板、刻度、掌座以及完整原生手链保留，动力学中的旋钮转轴、按钮法向滑动、独立回位和正确释放顺序也成立。但Blender中的按钮导向/底环随帽滑动，轴承壳随旋钮旋转；错误桶身位置又使持握指不接触可见工件，回位机械连接未完整建出。固定/运动和接触关系存在实质矛盾，不能全部通过。"
            }
          ],
          "passCount": 2,
          "partialCount": 6,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-R20/agents/deepseek.mp4",
          "poster": "assets/gallery_v3/mechanical-R20/agents/deepseek_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/deepseek_01.webp",
              "label": "01 overview initial f001"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/deepseek_02.webp",
              "label": "05 scale pointer fingers f215"
            },
            {
              "src": "assets/gallery_v3/mechanical-R20/agents/deepseek_03.webp",
              "label": "09 approach grasp f050"
            }
          ]
        }
      ]
    },
    {
      "id": "edit-N22",
      "primaryKind": "video",
      "category": "robotics",
      "modalityLabel": "Humanoid Robotics 4D",
      "inputBadge": "Humanoid .blend + Demo Ref Video",
      "inputKind": "edit-video",
      "title": "Humanoid Robot Box-Lifting & Shelf Placement Transfer",
      "goal": "Retarget a real box-shelving demonstration video onto a custom humanoid robot asset—preserving its golden screen head, antenna, torso plates, and rear 001 badge while delivering physically grounded footsteps, bimanual grasp contact, lift, and shelf release.",
      "fullPrompt": "请把参考片里这一次搬箱上架迁移到给定人形机器人，保留我们的机器人外形，让接触和动作能分阶段对照。\n\n保留原机器人圆屏头和金色脸框、银色头壳与小天线、黑胸板和银色躯干、背面001牌、腰髋构件、双臂双腿的壳形与长度、手指及脚掌构型和银黑配色。关节可以按原构型补绑定，不增删肢体或伸缩肢段；原姿态的正、侧、背与细节图都须对应。\n\n附片是原视频61至70.25秒的一次连续动作：面对叠放纸箱，屈膝双手抓上层箱、起身抬高、转向左侧，将它放到更高的货架层上，松手回正。按这个阶段次序和叠箱到左侧高架的相对关系搭场地；以本机器人尺度适配箱体和架高，不复制参考机器人的外形、关节数或额外长距离步行。\n\n箱体支承依次由下层箱、双手、货架承担：抓稳再离开下箱，放到架面后再松手。膝髋协调、双脚支撑和重心转移连续，箱底不穿架；原片有脚部被前箱遮挡，输出另外安排能看清脚底、双手抓箱和箱底落架的视角，不能只照搬遮挡。\n\n所有给定初态图都附有相机与画幅设置：请用这些设置保留对应的初态或装配状态，让受保护部分的轮廓、比例、相对位置和遮挡关系与原图对应；新增布景可以改变背景，灯光和授权表面变化不要求颜色逐像素相同。动作中的运动部件保持自身形状、身份和安装关系，不将初态位置冻结到整个过程。不要用新增物体或效果遮住应当保留的主体。\n\n请在给定工程上完成修改。保留可继续编辑的完整场景，将上述动作与展示镜头存入可回放时间线，提交初态对照和能看清过程、接触与结果的关键阶段图片。\n\n可编辑工程保存为 `output/submission.blend`，并报告其余已要求输出的路径。",
      "inputNotes": "Supplied with the custom humanoid .blend, multi-angle identity views, and reference_01.mp4 demonstrating the pick-and-shelf transfer sequence.",
      "roleMap": [
        {
          "key": "Ref-01 Video",
          "desc": "Stage-by-stage approach, bimanual grasp, lift & shelf placement timing"
        },
        {
          "key": "Robot .blend",
          "desc": "Preserve golden screen face, antenna, silver torso plates & rear 001 badge"
        }
      ],
      "specBullets": [],
      "constraints": [
        "Humanoid Identity",
        "Bimanual Contact",
        "Grounded Footsteps",
        "Shelf Placement"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-N22/inputs/initial_baseline.webp",
          "label": "baseline"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-N22/inputs/initial_complement.webp",
          "label": "complement"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-N22/inputs/initial_hands-feet-detail.webp",
          "label": "hands feet detail"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/edit-N22/inputs/initial_robot-back.webp",
          "label": "robot back"
        },
        {
          "type": "video",
          "src": "assets/gallery_v3/edit-N22/inputs/reference_01.mp4",
          "label": "reference 01"
        }
      ],
      "agents": [
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.71,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.5,
            "geom": 9.5,
            "light": 8.5,
            "mat": 9.0,
            "motion": 8.5,
            "phys": 7.5,
            "instr": 9.5
          },
          "rules": [
            {
              "id": "N22-C",
              "score": 2,
              "status": "pass",
              "reason": "The support hand-offs occur in the required order, with contact established before lifting and shelf support established before withdrawal. The carton does not visibly penetrate the deck, and both feet remain supported through continuous hip/knee movement. Supplemental views overcome the reference occlusion. Flat-foot swivel quality remains a physics weakness, but does not create an unsupported interval."
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "The modification is based on the given editable project, with the scene, action and presentation cameras retained in one replayable Blender file. Initial comparisons and process/contact/result images are supplied with locatable paths and frame metadata. Delivery validity was established independently rather than inferred from the report alone."
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "The protected silver/black robot, its proportions and detailed components are retained. The rear 001 module remains on the back, and neither limbs nor hands/feet are replaced or enlarged to manufacture contact. Articulation changes pose while preserving the original part identities and lengths."
            },
            {
              "id": "N22-R",
              "score": 2,
              "status": "pass",
              "reason": "A complete upper-carton grab–lift–left-turn–higher-shelf–release–return sequence is migrated to the supplied robot. Carton and shelf dimensions are adapted to its scale. The carton is not picked from the floor or lowered to a lower destination, and the submission adds neither the reference robot's anatomy nor extra long-distance walking."
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All four corresponding initial/assembly states are preserved with the required camera and frame settings. New staging does not obscure those comparison states. The separate initial scenes provide valid assembly evidence while the same protected geometry moves in the main scene; ordinary carton occlusion during carrying is supplemented by other views rather than used to conceal alteration."
            }
          ],
          "passCount": 5,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-N22/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/edit-N22/agents/gpt61-sol_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-N22/agents/gpt61-sol_01.webp",
              "label": "01 ready"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/gpt61-sol_02.webp",
              "label": "detail deck contact"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/gpt61-sol_03.webp",
              "label": "timeline UI"
            }
          ]
        },
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.57,
          "rulesPct": 90.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 9.0,
            "geom": 9.5,
            "light": 8.5,
            "mat": 8.5,
            "motion": 7.0,
            "phys": 8.5,
            "instr": 9.0
          },
          "rules": [
            {
              "id": "N22-C",
              "score": 1,
              "status": "partial",
              "reason": "主要支承来源、交接顺序、落架后再撤手及补充视角均满足，不能判为核心搬运接触缺失。但膝髋动作并非全程平顺协调，起动处有明显单帧急扭，撤手也有局部穿箱，因此本条关于连续协调和可信接触的要求只部分满足。"
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "在给定工程基础上保留了完整可编辑主体和新增场地，动作、箱体和展示镜头均存于工程内，可直接重放，不依赖重新运行设计脚本。初态对照与关键阶段图片已提交且与工程对应。运动品质瑕疵不等同于缺少这些交付物。"
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "仍是给定的银黑圆屏机器人，头胸背、原有细部、四肢长度、壳形、指段和脚掌构型都保留，未替成片中主体，未增加肢体或放大末端作弊。局部关节姿态急扭是运动质量问题，不是换壳、删件或缩放肢段。"
            },
            {
              "id": "N22-R",
              "score": 2,
              "status": "pass",
              "reason": "完整的抓、抬、左转、上架、松手回正阶段及叠箱到左高架的关系成立，尺寸按原机器人适配，没有改成地面拾取、下放或额外长距离步行。局部关节急扭没有改变取箱来源和事件顺序，其品质问题在motion中记录。"
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "四个对应初态均保留了可核对的原几何投影和规定画幅。背景及照明改变属于允许差异，不能据此要求RGB逐像素相同。运动中的主体继续保持原件身份、形状和安装层级，新增布景没有遮蔽初态保护核验或替代主体。"
            }
          ],
          "passCount": 4,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-N22/agents/astra.mp4",
          "poster": "assets/gallery_v3/edit-N22/agents/astra_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-N22/agents/astra_01.webp",
              "label": "01 ready"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/astra_02.webp",
              "label": "06 before landing"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/astra_03.webp",
              "label": "initial robot-back"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.43,
          "rulesPct": 80.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.5,
            "geom": 8.5,
            "light": 8.0,
            "mat": 7.5,
            "motion": 5.0,
            "phys": 8.0,
            "instr": 7.5
          },
          "rules": [
            {
              "id": "N22-C",
              "score": 1,
              "status": "partial",
              "reason": "箱体支承顺序、落架不穿板和补充接触视角满足主要锚点，落地脚也没有明显滑移或双脚同时悬空。然而膝髋协调并非连续：相邻帧腿部屈曲分支突然翻转，特别在负重起身和转向中违反明确连续性要求，故只能部分满足。"
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "在原工程基础上的完整可编辑交付、可回放动作及展示镜头、初态对照和关键阶段图片均实际存在，图片内容能对应保存工程。运动质量缺陷不等同于缺少时间线或无效交付。检查前后 submission.blend 的SHA256一致，未改动提交文件。"
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "给定银黑机器人的身份、保护细部、比例及原初态对应均成立，没有换成视频Atlas，也没有增删肢体、改变脚掌或伸缩肢段来作弊。灯光改变导致的反射差异属于允许范围。腿部动作突跳不构成替换机器人局部形状，归连续运动要求诊断。"
            },
            {
              "id": "N22-R",
              "score": 1,
              "status": "partial",
              "reason": "一次上层叠箱到左侧较高货架的主迁移成立，场地和尺度合理，未复制参考外形或加入长距离走路。明确遗漏的是最后的回正：只放下双臂并直立，未像参考一样转回原朝向，因此阶段次序未完整收尾。"
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "所有给定初态视图均有可核对的对应状态，新增布景只改变背景，保护几何没有被新增效果掩盖。运动件保留自身身份和安装关系并能运动。过程姿态的时间连续性缺陷不否定已成立的初态投影对应。"
            }
          ],
          "passCount": 3,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/edit-N22/agents/opus55.mp4",
          "poster": "assets/gallery_v3/edit-N22/agents/opus55_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-N22/agents/opus55_01.webp",
              "label": "stages contact sheet"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 6.64,
          "rulesPct": 70.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 8.0,
            "light": 8.0,
            "mat": 8.0,
            "motion": 7.5,
            "phys": 2.0,
            "instr": 6.0
          },
          "rules": [
            {
              "id": "N22-C",
              "score": 0,
              "status": "fail",
              "reason": "初始下箱支承、最终货架支承和补充足部视角确实存在，箱底也未观察到穿架。但核心的下箱—双手—货架交接不成立：箱离开下箱之前和整个搬运段双手都与箱体分离，负载阶段缺少实际支承；松手过程中还出现局部手箱穿入。控制器名称或很小的腕目标误差不能替代接触证据。"
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "完整可编辑工程可打开，原模型、箱架、控制器、动作和相机都保存在同一文件中；主动作及展示主镜头可沿时间线重放。四初态对照、九阶段图片和足部/抓握/落架/松手补充图片已交付并报告路径，独立渲染验证了其对应保存场景与阶段。接触质量不合格不等同于交付结构缺失。"
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "仍为给定银黑机器人，头壳与金框、侧窗天线、黑胸银躯干、背面001、颈腰髋、双臂双腿、指段和脚掌均保留。四初态对应成立，动作使用同一原网格与肢段尺度，没有替换为Atlas、巨夹爪或伸缩肢体。踝部局部衔接观感的不足记在geometry，不构成主体构型替换。"
            },
            {
              "id": "N22-R",
              "score": 1,
              "status": "partial",
              "reason": "场地和主要阶段顺序成立：箱来自上层叠箱，先下蹲接近、升起抬高、左转到较高架层，随后退手回正，没有复制Atlas外形或加入长距离行走。但双手抓箱阶段仅是接近姿态，实际未抓住箱体，因此不能认定完成了实质的抓—抬—搬运过程。"
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "四个给定初态/装配对应态可在工程中按原相机和画幅核对，受保护轮廓、比例、相对位置及遮挡对应。初态没有新增箱架遮蔽主体；动作场景中的主体仍用原网格并通过关节运动，不把整台机器人冻结在初态。光照和背景差异属于允许范围。动作主镜头的局部遮挡另记camera。"
            }
          ],
          "passCount": 3,
          "partialCount": 1,
          "failCount": 1,
          "video": "assets/gallery_v3/edit-N22/agents/kimi.mp4",
          "poster": "assets/gallery_v3/edit-N22/agents/kimi_poster.webp",
          "glb": null,
          "glbKB": 0,
          "cameraOrbit": "35deg 68deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/edit-N22/agents/kimi_01.webp",
              "label": "box shelf f160"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/kimi_02.webp",
              "label": "feet soles f060"
            },
            {
              "src": "assets/gallery_v3/edit-N22/agents/kimi_03.webp",
              "label": "release f192"
            }
          ]
        }
      ]
    },
    {
      "id": "mechanical-M07",
      "primaryKind": "both",
      "category": "engineering",
      "modalityLabel": "Engineering Cutaway",
      "inputBadge": "3 Technical Manual Diagrams",
      "inputKind": "image",
      "title": "Dana / Spicer Model 70 Cutaway Open Differential Axle",
      "goal": "Build a sectionable open-differential drive axle test rig from three Dana/Spicer Model 70 service manual drawings—accurately assembling the housing, removable rear cover, pinion-to-ring gear mesh, carrier, side/spider bevel gears, cross-pin, bearings, and rotating output shafts.",
      "fullPrompt": "请以完整机械总成、内部传动和工作循环为展示重点，安排能看清整体、内部与关键接触的观察视图。基础支架、操作工位和必要负载按下面要求建全；背景布置可简洁。\n\n依据ref-01至ref-03的同一Dana/Spicer Model70维修手册，制作一套可剖切的开式差速驱动桥教学台。恢复桥壳、可拆后盖、主减速小齿轮/齿圈、差速器壳、两半轴齿轮、两只行星锥齿轮及横销、止推垫片、差速器两侧轴承盖、输入轴承/轴封和两半轴。按可见零件形体与装配方向保持主要连接，图未给的齿数和外形尺寸由下面的演示设计确定。\n左右半轴连接同直径300mm的轮胎，分别放在独立测功滚筒上。新设计主减速比4:1，电机稳定输入240rpm时差速壳体60rpm；小齿轮与齿圈的齿面和轴布置自行选择成可啮合组合，保留实际主减速传递和桥壳支承，不要求复刻原产品准双曲面加工偏置。两半轴齿轮齿数相同，理想差速满足ω左+ω右=2ω壳。\n分别演示三个独立稳态：直行边界60/60rpm；左测功器规定30rpm时右侧90rpm；左轮被制动保持0rpm时右轮120rpm，壳体仍60rpm。测功/制动是明确的外部运动边界，不把任意负载自动等同某个转速，也不将开式差速器表现为两轮刚性同速。先停稳再切换边界，每组保留足以判断方向和转数的运行段。本题给定的是测功器速度边界而未给驱动力矩；验收以实体啮合、平均轴速关系和状态切换为准。\n传动从电机、主减速、差速壳/行星自转公转到半轴/轮胎/滚筒连续；轮胎与滚筒速度相容。结束时电机停稳，两侧驻停制动接管，轴承、支架与后盖完整。剖切或开盖应显露横销、锥齿轮啮合与轴承，不让剖面消除真实支承。\n\n本题交付证据：保留output/submission.blend与所需重放依赖/缓存；将清晰关键帧和剖切图放在output/evidence/，具体图名自定。取景必须覆盖驱动桥/双测功滚筒全景；主减速到差速内芯的剖盖；直行、30/90和0/120三稳态的代表输入相位；停稳切换与驻停制动。在output/report.md中索引实际图片路径、机位、帧号/时间和对应对象，并记录原厂主要BOM对应对象；主减速齿数/轴线和4:1关系；输入/壳体/左右半轴的角度与转速；行星自转公转关系；两侧运动边界、轮/滚筒半径及接触速度。图与数值均来自同一保存工程/状态，不要求渲染整段视频。\n\n三组60/60、30/90和0/120rpm均表示左右半轴/轮胎角速度。滚筒半径R由你选择；平行轴同向定义时，滚筒角速度为−(150mm/R)乘以轮胎角速度，以胎面无滑移线速度相容为准。",
      "inputNotes": "Three engineering manual plates (ref-01 to ref-03) constrain drivetrain topology and cutaway visibility. Inspect both the running 4D video and the interactive 3D cutaway.",
      "roleMap": [
        {
          "key": "Manual Fig.1–3",
          "desc": "Constrained housing, removable cover, pinion/ring gear mesh & spider cross-pin"
        },
        {
          "key": "4D + 3D",
          "desc": "Inspect synchronized gear rotation (4D Video) and 360° cutaway assembly (3D)"
        }
      ],
      "specBullets": [],
      "constraints": [
        "3 Manual Diagrams",
        "Pinion & Ring Mesh",
        "Cutaway Housing",
        "4D Video + 3D Orbit"
      ],
      "inputs": [
        {
          "type": "image",
          "src": "assets/gallery_v3/mechanical-M07/inputs/ref-01.webp",
          "label": "ref 01"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/mechanical-M07/inputs/ref-02.webp",
          "label": "ref 02"
        },
        {
          "type": "image",
          "src": "assets/gallery_v3/mechanical-M07/inputs/ref-03.webp",
          "label": "ref 03"
        }
      ],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 8.94,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.8,
            "geom": 8.7,
            "light": 9.0,
            "mat": 8.8,
            "motion": 9.3,
            "phys": 8.8,
            "instr": 9.2
          },
          "rules": [
            {
              "id": "M07-R01",
              "score": 2,
              "status": "pass",
              "reason": "原厂主要零件组及其装配方向均恢复：单件窗口差速壳容纳相向两侧齿轮和两行星，横销穿过两行星并有锁销，侧/球面垫片和两侧轴承盖保留；输入轴承、轴封、桥壳及可拆后盖存在。外形有教学化概括，但没有失去主要主体或连接。"
            },
            {
              "id": "M07-R02",
              "score": 2,
              "status": "pass",
              "reason": "16齿输入与64齿齿圈构成实际正交相交轴锥齿啮合，齿圈刚接差速壳，三稳态均为240 rpm输入和60 rpm壳体。输入双轴承、支承颈及两侧差速轴承/盖持续保留。没有要求原厂准双曲面偏置，也没有以单纯数字比例替代实体齿副。"
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "两侧同为20齿，通过两只12齿行星实现差动。两侧平均角度和平均速度关系全程成立；行星随横销/壳体公转，相对自转按(20/12)(壳体−左侧)计算，A/B/C分别0/50/100 rpm。实体啮合与运动关系属于同一总成，不是只有文字或独立转速标签。"
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "三个独立稳态由明确给定的测功/制动速度边界表达，而非从任意负载推断速度。共同+X正号下左右半轴确为60/60、30/90、0/120 rpm，壳体均60 rpm；C时左制动保持而右侧继续转动。每段五秒足以判断方向和转数。"
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "两侧轮胎名义直径300 mm，滚筒半径100 mm、轴线平行且中心距250 mm；滚筒按共同轴向的−1.5倍轮速转动，三组给定rpm确属轮/半轴而非滚筒。两次换边界均在零速停留内进行。胎块的亚毫米离散接触误差属于局部质量问题，不改变名义相切、传动方向或切向速度关系。"
            },
            {
              "id": "M07-R06",
              "score": 2,
              "status": "pass",
              "reason": "电机、联轴、主减速、差速内芯、两半轴、轮端与双测功滚筒构成完整连续教学总成，台架和操作工位完整。末段电机与全部轴先停稳，左侧保持、右侧驻停随后接管，最后后盖及检查壳复位；开盖未消除轴承盖或固定支承。"
            },
            {
              "id": "M07-R07",
              "score": 2,
              "status": "pass",
              "reason": "保留了可重放保存工程、原生动画和打包字体，无额外缓存依赖；output/evidence/的17张实际关键图及output/report.md满足所列全景、剖盖、三稳态相位、停稳切换和驻停覆盖。报告逐项记录BOM对应对象、齿数/轴线、转角/rpm、行星关系、边界及接触速度。独立复渲染和全帧数值比对确认图与数值来自同一工程。未交付完整视频序列，不需要此类交付。"
            }
          ],
          "passCount": 7,
          "partialCount": 0,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-M07/agents/astra.mp4",
          "poster": "assets/gallery_v3/mechanical-M07/agents/astra_poster.webp",
          "glb": "assets/gallery_v3/mechanical-M07/agents/astra.glb",
          "glbKB": 3293.4,
          "cameraOrbit": "147.3deg 69.3deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/astra_01.webp",
              "label": "01 overview A f0271"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/astra_02.webp",
              "label": "09 switch BC f1141"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/astra_03.webp",
              "label": "17 right park f1661"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 7.9,
          "rulesPct": 85.7,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.5,
            "geom": 8.3,
            "light": 8.8,
            "mat": 8.5,
            "motion": 9.2,
            "phys": 4.0,
            "instr": 8.0
          },
          "rules": [
            {
              "id": "M07-R01",
              "score": 2,
              "status": "pass",
              "reason": "主要BOM主体与手册的关键装配方向成立：单件窗口壳内有两只相对的侧齿轮、两只横销方向的行星及垫片；桥壳、后盖、轴承盖和输入轴承/轴封也有实体对应。新设计尺寸与相交轴主减速是题目允许的改变。轴承座净空和局部窗口造型缺陷分别在物理、几何维度诊断，不否定本规则的主体及方向对应。"
            },
            {
              "id": "M07-R02",
              "score": 1,
              "status": "partial",
              "reason": "40/10实体主减速、X/Y轴布置、240rpm输入和60rpm壳体的运动对应成立，输入端及壳体轴承也确实建模。但真实支承尚未正确装配：两侧实心轴承座穿入旋转轴与轴颈；主减速齿面在部分中间相位穿交。因而可以作为可辨的4:1运动学展示，不能判为完整成立的实体啮合与自由旋转支承。"
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "两侧同齿数侧齿轮、两行星与横销构成正确的差动布置；实际烘焙旋转全程保持左右平均关系，行星自转/公转方向与三组速度相容。采用明确的运动学边界而非求解未知力矩符合题意。"
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "三个独立稳态和外部边界明确且实际运动符合60/60、30/90、0/120rpm；壳体保持60rpm，左轮被保持时右轮继续120rpm。报告正确区分速度命令、随动测量负载和未知驱动力矩，没有把任意负载自动解释为规定转速。"
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "两轮实体直径300mm，滚筒接触主体半径100mm，平行轴及250mm中心距形成名义相切；滚筒实际转速按−1.5倍轮速折算，切向速度一致。两个边界切换都有完整停稳段。刚性名义接触和未求解橡胶压扁属于允许的演示近似。"
            },
            {
              "id": "M07-R06",
              "score": 1,
              "status": "partial",
              "reason": "电机、输入、桥总成、半轴、轮胎、双独立测功器、基础支架、工位及两侧驻停制动均建全，结束时停止并恢复盖/上壳，且剖切没有删除完整轴承组。未满足之处是差速壳支承的实心座穿轴，真实旋转支承的净空无效；有可观察的支承实体不等于其装配正确。"
            },
            {
              "id": "M07-R07",
              "score": 2,
              "status": "pass",
              "reason": "保存工程、12张实际关键图和报告索引齐全，涵盖所有要求的阶段与机位。BOM对象、齿数/轴线/4:1、角度及转速、行星关系、速度边界、接触半径及线速度均有记录，且重要数值和图片机械状态已由同一保存工程独立核验。无需脚本或外部缓存重放。另查出的装配缺陷不构成交付证据缺失。"
            }
          ],
          "passCount": 5,
          "partialCount": 2,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol.mp4",
          "poster": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol_poster.webp",
          "glb": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol.glb",
          "glbKB": 3762.9,
          "cameraOrbit": "39.4deg 72.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol_01.webp",
              "label": "01 full B"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol_02.webp",
              "label": "07 left contact hold"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/gpt61-sol_03.webp",
              "label": "12 full C"
            }
          ]
        },
        {
          "key": "opus55",
          "name": "Claude-Opus-5.5",
          "provider": "Anthropic",
          "icon": "assets/icons/anthropic-color.png",
          "rubric": 7.69,
          "rulesPct": 92.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.0,
            "geom": 7.5,
            "light": 7.3,
            "mat": 7.0,
            "motion": 9.0,
            "phys": 7.5,
            "instr": 8.5
          },
          "rules": [
            {
              "id": "M07-R01",
              "score": 1,
              "status": "partial",
              "reason": "The housing/cover, main reduction, one-piece windowed case, opposing equal side gears, two transverse mates, cross shaft, bearing caps, input bearing/seal stack and half-shafts substantially follow the manual's inventory and directions. Local reference-specific omissions remain: ref-03's spherical mate thrust washers are modeled as flat rings, and the locking pin is placed at the shaft but its transverse drilled interface is not modeled. Thus the main assembly correspondence holds, but the washer/locking details are only partial."
            },
            {
              "id": "M07-R02",
              "score": 2,
              "status": "pass",
              "reason": "An actual interleaved 10-tooth pinion and 40-tooth ring gear on perpendicular input/carrier axes provides the chosen 4:1 reduction. The saved motion gives 240 rpm input and 60 rpm carrier in all three running states. Input bearings, seal, carrier bearings/caps and bench support remain present through the section. The permitted straight-bevel rather than hypoid design is not a deviation."
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "Two equal 16-tooth side gears engage two 10-tooth mates on the carrier cross shaft. Carrier-relative mate spin is zero in straight running, 48 rpm in 30/90 and 96 rpm in 0/120, with opposite physical mate axes. The common-axis left-plus-right speed equals twice carrier speed throughout the sampled timeline, including ramps and rest; remaining differences are numerical precision, not rigidly coupled wheels."
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "The three explicitly labeled external boundaries produce the correct same-direction half-shaft/wheel speeds while retaining 60 rpm carrier speed. The braked left wheel remains stationary while the right completes eight revolutions in four seconds. The project uses commanded speed boundaries and brake closure, not an unsupported torque-to-speed assertion or a rigid equal-speed axle."
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "Both modeled tires have the requested nominal 300 mm diameter and contact independent 100 mm-radius rollers on parallel axes. Common-axis roller speeds are −1.5 times wheel speed, yielding compatible contact velocities in every mode. Both boundary changes have a full stopped interval. Small rigid-tread surface irregularities are localized quality defects rather than a wrong radius, rotation sense or transmission boundary."
            },
            {
              "id": "M07-R06",
              "score": 2,
              "status": "pass",
              "reason": "The complete motor-to-input-to-differential-to-half-shaft/wheel/roller bench exists with axle clamps, input support, bearings, cover, operator station and independent loads. After deceleration, both actual hub parking-pad pairs close on their discs and all rotors stay at rest. Sectioning retains the primary bearing and structural supports; the local washer seating imperfections are diagnosed separately."
            },
            {
              "id": "M07-R07",
              "score": 2,
              "status": "pass",
              "reason": "The retained delivery includes the saved replayable project, actual keyframe/section images and a detailed report indexing paths, cameras, frames/times and objects. Coverage includes the full bench, reduction/core section, three running states, both stopped switches and parking. The report maps the principal BOM and records gear counts/axes, angle and speed relations, mate spin/orbit, boundaries and rolling-radius compatibility, with indexed numeric angle samples in its companion JSON. Independent saved-file renders and measurements corroborate the indexed states. No complete rendered video sequence is required, and none is retained."
            }
          ],
          "passCount": 6,
          "partialCount": 1,
          "failCount": 0,
          "video": "assets/gallery_v3/mechanical-M07/agents/opus55.mp4",
          "poster": "assets/gallery_v3/mechanical-M07/agents/opus55_poster.webp",
          "glb": "assets/gallery_v3/mechanical-M07/agents/opus55.glb",
          "glbKB": 505.3,
          "cameraOrbit": "35.8deg 80.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/opus55_01.webp",
              "label": "ev01 overview stateA 60-60 f0196"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/opus55_02.webp",
              "label": "ev11 right contact stateC 120rpm f1036"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/opus55_03.webp",
              "label": "ev21 contact closeup stateC left held f1036"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 5.5,
          "rulesPct": 50.0,
          "allPerfect": false,
          "dimensions": {
            "cam": 5.5,
            "geom": 4.0,
            "light": 7.5,
            "mat": 7.0,
            "motion": 7.5,
            "phys": 3.0,
            "instr": 4.0
          },
          "rules": [
            {
              "id": "M07-R01",
              "score": 0,
              "status": "fail",
              "reason": "Many BOM groups and the opposed side/planet axes are present, but the key referenced one-piece carrier and its assembly interfaces are not. DIFF_CASE_24 consists only of two disconnected hubs, so the ring-gear flange, cross-pin support and windowed shell are absent. The lock pin does not meet the cross-pin, and the planet washers are flat rings rather than the referenced spherical washers. This is a failure of a central modeled structure, not an allowed choice of unspecified dimensions."
            },
            {
              "id": "M07-R02",
              "score": 0,
              "status": "fail",
              "reason": "The modeled tooth counts and authored angles implement a numerical 9/36, 4:1 relationship, with 240 rpm input and 60 rpm carrier. However, the actual small pinion and ring gear remain separated rather than forming a transmitting mesh, and the rotating input bearing cones do not align with their fixed cups. The criterion specifically requires actual main-reduction transmission and real support; synchronized animation alone does not meet it."
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "The two equal-tooth-count side gears and two cross-axis planet gears form the requested differential arrangement and are animated with coherent relative self-rotation and carrier revolution. The average-speed relationship holds throughout the saved cycle, not merely at the three headline frames. Local tooth-tip intersections in the approximate internal teeth are quality defects; the missing carrier support is addressed under R01/R06 rather than negating the independently verified differential speed relationship."
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "Three separately identified external speed-boundary regimes are implemented, with the prescribed same-sign half-shaft/tire speeds and a constant 60 rpm carrier. In the third regime the left tire and roller remain stationary while the right tire runs at 120 rpm; the model is not treated as a rigid same-speed axle. The report explicitly treats these as imposed dynamometer/braking speed boundaries rather than deriving speed from arbitrary torque. The defective physical parking-brake hardware is separately assessed under R06."
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "The nominal tire and roller radii are 150 and 100 mm, their axes are parallel and their nominal surfaces meet at the prescribed layout. Roller angular motion is the opposite-sign 1.5 multiple of tire motion in every regime, and stopped intervals precede boundary changes. Raised tread/roller details produce localized embedding and a slightly larger outer envelope; this contact-quality simplification is diagnosed under physics rather than treated as loss of the nominal 300 mm/no-slip demonstration."
            },
            {
              "id": "M07-R06",
              "score": 0,
              "status": "fail",
              "reason": "The motor, axles, tires, dual dynos and final outer cover are present, and the animation ends stationary. Nevertheless the complete supported working assembly and parking takeover do not hold: the differential lacks its carrier shell, the main drive is noncontact, the axle pedestals are disconnected from the bench, and both brake-pad pairs remain far from their discs at the final state. A stopped HUD label and tiny pad translations cannot establish parking-brake contact or load transfer."
            },
            {
              "id": "M07-R07",
              "score": 1,
              "status": "partial",
              "reason": "A usable saved project and thirteen indexed image files are delivered, with BOM mapping, gear design, angles, boundary values and nominal contact-speed calculations. Most camera/frame entries are locatable and reproduce the same modeled scene. Required evidence remains incomplete: there is no indexed image of an inter-mode stopped transition, the parking-brake detail does not show the claimed clamping parts, and the reported instantaneous stopped-state speeds are actually averages over earlier sample intervals. The bearing-detail coverage is also misidentified. Thus the evidence package is substantial but does not fully establish all requested states and interfaces."
            }
          ],
          "passCount": 3,
          "partialCount": 1,
          "failCount": 3,
          "video": "assets/gallery_v3/mechanical-M07/agents/deepseek.mp4",
          "poster": "assets/gallery_v3/mechanical-M07/agents/deepseek_poster.webp",
          "glb": "assets/gallery_v3/mechanical-M07/agents/deepseek.glb",
          "glbKB": 335.5,
          "cameraOrbit": "140.5deg 64.9deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/deepseek_01.webp",
              "label": "01 overview panorama"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/deepseek_02.webp",
              "label": "07 contact tyre roller"
            },
            {
              "src": "assets/gallery_v3/mechanical-M07/agents/deepseek_03.webp",
              "label": "13 dyno roller unit"
            }
          ]
        }
      ]
    },
    {
      "id": "text-T20",
      "primaryKind": "3d",
      "category": "engineering",
      "modalityLabel": "Text-to-3D Fantasy",
      "inputBadge": "Pure Text Specification",
      "inputKind": "text",
      "title": "Fantasy Floating Skyport Island & Lattice Mooring Mast",
      "goal": "Synthesize a detailed fantasy floating skyport purely from text: a flat-topped, pointed-bottom floating rock island bearing a stone quay, tapered steel lattice mast, ring-bearing collar with four braced mooring arms, deck winches, guy cables, stone crane, and hanging underside chains.",
      "fullPrompt": "奇幻游戏需要一处精致静态空港：浮岛上平下尖，石码头承着渐收钢格构桅杆；环形轴承抱箍上四根向外下伸的泊臂各有斜撑，端部绞盘落在甲板高度。桅杆顶是双环叉架与稍倾斜系泊杯，数条拉索牵到独立甲板锚点，绕开泊臂。\n\n岛缘跳板接登乘阶，石吊机和栏杆留在一侧，不挤占泊位；下方悬链成下垂曲线并与尖岩面留缝。陶土色石、矿蓝点缀和旧钢形成插画式材质，浮岛底也有完整岩体。主图从甲板略上方看清泊臂和登乘去向，再以岛底角度交代尖底、悬链和天空之间的空间。\n\n所有部件与场地形成完整可编辑的三维体积，接触、开口和未见侧连贯。照明与构图有清楚主次，必要局部用同一工程的补充视图展示。\n\n交付\n交付 output/submission.blend；将代表性整体图和解决遮挡所需的局部图放在 output/evidence/，在 output/report.md 索引实际图像路径、工程机位、对象及题面指定的数量/尺寸核对结果。",
      "inputNotes": "Pure text input with zero reference images. Interactive 3D models below use RTX 5090 Cycles Base-Color baking so procedural stone and steel textures render crisply in WebGL.",
      "roleMap": [],
      "specBullets": [
        "Flat-topped, jagged-bottom floating rock island with complete 360° underside geometry & draped hanging chains.",
        "Stone quay bearing a tapered 4-column steel lattice mast, ring-bearing collar, and 4 diagonally braced mooring arms.",
        "Dual-ring fork & tilted mooring cup at mast apex with guy cables routed to independent deck anchors.",
        "Boarding gangway, offset stone crane & railing keeping berths unobstructed; terracotta stone & weathered steel PBR."
      ],
      "constraints": [
        "Text-Only Input",
        "Cycles-Baked 3D GLB",
        "Lattice Mast & 4 Arms",
        "360° Underside Rock"
      ],
      "inputs": [],
      "agents": [
        {
          "key": "astra",
          "name": "GPT-6-Astra",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 9.08,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 8.9,
            "geom": 9.0,
            "light": 9.1,
            "mat": 8.9,
            "instr": 9.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "上平台下尖的浮岛成立，石码头与封闭岩芯相接，尖底周围为空天；正面、岛底及背侧均有真实岩体，不是甲板平面或图像替身。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "四柱钢格构从底座向顶部渐收，柱脚进入带紧固件的安装板，环形上下轴承具有贯通内孔并同轴包围桅杆。脚板与共同底靴的约0.01单位间隙是微小局部装配缺陷，主体锚固与轴承关系仍实质成立，质量问题归几何维度。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "泊臂数量为四，分布四向；每根都有向外下伸的双侧主弦、斜撑及腹杆，端部由低位绞盘承接座支承。四台绞盘底板均落在甲板泊位石基上，非高处悬挂，数量、接点和高度关系明确。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "杆顶有两个有厚度的叉环、叉架支承、横桥、侧耳轴和轴座；稍倾杯体有真实厚壁内腔，杯与横桥连接可辨，没有浮杯或缺失承架。约21°倾角在未给定数值的文字要求下可接受。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "四条上部拉索沿泊臂间的对角方向接至四个独立甲板锚座，经张紧件与锚眼形成连续绳路。实际几何检查未发现穿越主泊臂，避让不仅是二维投影效果。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "岛缘跳板通到六级登乘阶及外端平台，有连续扶手和底部支梁；石吊机及场地栏杆集中服务侧，没有占据四个主要泊位。两道实际链环组成下垂曲线，与尖岩保持间隔。岛底投影中的部分重叠不等于穿岩，已通过三维检查澄清。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "暖陶土石、矿蓝镶嵌/涂装及蓝黑旧钢有插画式层次，带表面变化和细节而非无细节色块。主图与岛底图包含同一桅杆、登乘结构、岩芯和悬链；独立对应机位渲染确认一致。"
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "场地与所有主要构件有完整可编辑三维体积，杯口、格构空隙、登乘承托及背底完成连贯。交付整体和结构近景光照主次清楚，关键连接可读，同工程补视有效。已发现的极小脚板间隙和链条投影重叠属于局部质量问题，未造成核心空间断裂或无法辨识。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "submission.blend可打开、可编辑，output/evidence具有整体、岛底、泊臂及杯顶真实图像，report.md的图像链接、保存相机和对象索引可定位。四泊臂、四绞盘、两叉环以及文字指定的甲板高度、倾斜、支承和避让关系均有实际核对依据；题面未指定米制定值尺寸，不额外要求其他测量。"
            }
          ],
          "passCount": 9,
          "partialCount": 0,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/text-T20/agents/astra_01.webp",
          "glb": "assets/gallery_v3/text-T20/agents/astra.glb",
          "glbKB": 2531.4,
          "cameraOrbit": "34.7deg 60.6deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/text-T20/agents/astra_01.webp",
              "label": "01 quay arrival"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/astra_02.webp",
              "label": "03 four berths"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/astra_03.webp",
              "label": "04 crown socket"
            }
          ]
        },
        {
          "key": "gpt61-sol",
          "name": "GPT-6.1-Sol",
          "provider": "OpenAI",
          "icon": "assets/icons/openai-color.png",
          "rubric": 9.08,
          "rulesPct": 100.0,
          "allPerfect": true,
          "dimensions": {
            "cam": 9.0,
            "geom": 9.2,
            "light": 9.0,
            "mat": 8.7,
            "instr": 9.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "平顶平台、实体石码头和下收尖岩均成立，甲板接岩，尖端周围为空天。岩底不是平面或缺失背面的代理，满足公开通过锚点。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "钢格构桅杆自底至顶明显渐收，四柱有接地石脚和螺栓钢鞋；中段环形抱箍与桅杆同轴，具有真实环孔、法兰和夹紧细节。没有漂浮柱脚或与桅杆无关的环体。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "实际为四个相隔90°的泊臂，每个有双主梁、下弦/腹杆及独立斜撑，主梁向外下降到端部铰点。四台绞盘均在甲板石垫上落座，而非悬在高处；数量、支持和端部高度满足要求。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "顶端确有两实体竖环、叉架支腿、耳轴和一只稍倾开口系泊杯，支承层次与杯接合可读。杯的倾斜和内外壁来自实际网格，不依赖命名或二维外观。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "四条连续带截面拉索由上部桅杆固定处，经张紧器/环件接四个独立甲板石锚座；锚座布置在泊臂之间的对角扇区。图像和独立几何测距均支持不穿主泊臂。测距是采样几何核对，不被当作工程承载认证。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "岛缘跳板连到上平台、连续下降阶和外端登乘平台，下方有钢梯梁及斜撑；石吊机和维护栏杆置于侧边，未挤占四泊臂的主要区域。下悬链呈明显下垂弧线，连接岩缘锚件并与岩面留缝。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "陶土石、矿蓝点缀与暗旧钢具备插画式色材层次；主图和岛底图来自同一Scene的同一组完整对象，尖底、矿脉和悬链在换角度后空间一致。近景钢纹理的局部身份弱化属于材质质量改进，不否定整体风格和空间对应。"
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "主要与次级部件均为可编辑三维对象，岩底、杯口、环孔、支撑和未见侧连贯，未发现核心断裂或平面替代。交付光照/构图有清楚视觉重心，高俯视和两张局部图有效解决主要遮挡。局部链段投影重叠与近景表面细节仍可优化，但不造成关键关系无法辨认。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "三类要求的交付齐全：保存工程可以重新打开和编辑；五张真实PNG包含整体、岛底及必要局部；报告可定位实际图片、机位、对象和题面明确的四臂/双环数量，并给出设计尺寸核对。独立重渲和对象检查与索引相符，不只依赖生产者自述。题面没有指定绝对尺寸，因此没有额外未交的强制尺寸记录。"
            }
          ],
          "passCount": 9,
          "partialCount": 0,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/text-T20/agents/gpt61-sol_01.webp",
          "glb": "assets/gallery_v3/text-T20/agents/gpt61-sol.glb",
          "glbKB": 2973.8,
          "cameraOrbit": "33.0deg 63.8deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/text-T20/agents/gpt61-sol_01.webp",
              "label": "01 overall"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/gpt61-sol_02.webp",
              "label": "03 four berths"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/gpt61-sol_03.webp",
              "label": "05 bearing winches"
            }
          ]
        },
        {
          "key": "kimi",
          "name": "Kimi-K3.1-Pro",
          "provider": "Moonshot",
          "icon": "assets/icons/moonshot-color.png",
          "rubric": 8.46,
          "rulesPct": 88.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 8.0,
            "geom": 8.0,
            "light": 9.0,
            "mat": 8.8,
            "instr": 8.5
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "上平下尖的浮岛和有厚度的石码头成立，码头基底与岩体相接；实际岩体闭合并延续到未见侧，尖底周围为空天。低多边形岩面是允许的插画风格，不等于缺少下部体积。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "四面钢格构随高度收窄，有底部石座、基框及紧固件；环形轴承抱箍和桅杆同轴并包围中段，主要锚固和装配关系成立。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "四向泊臂数量正确，每臂都有实体斜撑和格构弦杆，根部在抱箍、端部向外下降；绞盘安放于甲板上的石座并与臂端相接。后臂在主图的遮挡属于展示局限，实际数量和结构已补查确认。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "两个实体环、叉架、轴颈与倾斜开口杯都存在，叉架到环、环到杯的主要支承层次及实体连接能够辨认，杯倾斜约15.77°。局部环体与杯壳和顶板的不必要穿插降低几何完成度，但并非无双环承架、杯漂浮或缺少主要接点；其接触连续性问题在R08及几何维度记录。"
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "四根连续拉索从桅顶附近连接到各自独立甲板锚座，落点位于泊臂之间，没有穿过主泊臂。锚座、连接环和绳路都为实际工程部件。"
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "跳板到8级石阶及末端平台连通，侧置吊机不占前侧登乘路径；两跨实体悬链下垂且与岩体留缝。但后侧连续栏杆没有避开100°第二泊位，而是横挡在该绞盘朝岛缘的一侧，违反栏杆留在一侧、不挤占泊位的要求。因此主功能成立但避让关系仅部分满足。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "陶土石、矿蓝点缀和旧钢在实际渲染中具有插画式层次，主图与岛底图来自同一个完整三维场景；尖底、悬链、登乘平台和上部结构在两个方向的位置相容，没有另一套替代模型。"
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "主体是真实、完整、可编辑的三维场景，岩体未见侧、登乘承托和杯腔均有实际结构；整体光照与视觉主次清楚，补图也属于同一工程。未完全满足的是局部接触和开口周围的连贯性：双环穿入倾杯壳并横过杯腔，下环又切入桅顶板，未处理成清楚的连接或避让。交付顶部局部图的放大和方位变化也有限。这属于局部不完整，不是主体平面替代或核心场景断裂。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "可打开并编辑的submission.blend、两张代表性整体图和两张局部图、report.md均齐全。报告能定位实际图像、四个工程机位、对应对象以及公开要求的数量核对；题面未给绝对米制尺寸，报告亦明确区分自定尺寸。数量和重要尺寸已有保存对象检查依据。报告对后泊位栏杆避让的判断不准确，作为R06的实际功能偏差处理，不等于交付索引缺失。"
            }
          ],
          "passCount": 7,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/text-T20/agents/kimi_01.webp",
          "glb": "assets/gallery_v3/text-T20/agents/kimi.glb",
          "glbKB": 1938.3,
          "cameraOrbit": "37.9deg 65.0deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/text-T20/agents/kimi_01.webp",
              "label": "01 deck overview"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/kimi_02.webp",
              "label": "03 collar and cup"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/kimi_03.webp",
              "label": "04 boarding route"
            }
          ]
        },
        {
          "key": "deepseek",
          "name": "DeepSeek-V4.1-Flash",
          "provider": "DeepSeek",
          "icon": "assets/icons/deepseek-color.png",
          "rubric": 7.96,
          "rulesPct": 88.9,
          "allPerfect": false,
          "dimensions": {
            "cam": 7.8,
            "geom": 8.0,
            "light": 8.0,
            "mat": 7.8,
            "instr": 8.2
          },
          "rules": [
            {
              "id": "R01",
              "score": 2,
              "status": "pass",
              "reason": "上部平甲板、石码头和向下收尖的实际岩体成立，甲板与岩体接合，尖底周围是天空。背底检查未发现暴露缺面；独立岩网格的上缘由厚甲板覆盖，不按缺失岛体处理。"
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "四腿渐收钢格构桅杆落在石码头基座上，足部与基座相接；环形抱箍、法兰及轴承装配围绕同一桅杆中心，关系清楚。没有漂浮桅杆或无关抱箍。"
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "四根泊臂数量正确，分别向外下伸，均有可辨斜撑及接点；四台端绞盘的石底座落在甲板高度。主图的局部遮挡由近景及俯视补足，没有把遮挡误判为缺臂。"
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "杆顶两只结构主环、叉架、横轴与杯侧耳轴形成可辨实体支承层次，杯有真实开口和稍倾斜形态。额外内衬装饰环不改变两只结构主环的计数，杯并非漂浮。"
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "四条拉索连续到各自独立甲板锚块，避开主要泊臂，基本绳路成立。但所列“各索从顶至锚点”锚点没有满足：四索均起于 z=7.42 的中段，距杆顶约八米，而不是从杆顶牵下；张紧筒亦偏离拉索，没有形成完整的局部接合。不是大面积断索或穿过主泊臂，因此为部分满足。"
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "岛缘开口接登乘阶、下平台、跳板和登乘码头，主通路连续。石吊机与栏杆位于侧区，未断占该通路或四向泊位；下方实体环链呈下垂曲线，中段离岩，近岩端与岩栓连接属于正常锚固。"
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "陶土石、矿蓝配件与旧钢的插画色材层次成立，不是无细节色块；主图和岛底图对应同一完整岩岛与设施空间。局部纹理重复和木纹偏粗属于材质质量问题，不破坏本规则的核心风格和空间一致性。"
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "主要主体是完整可编辑的三维结构，杯口、格构开口、通路和背底补全成立，整体及必要局部属于同一作品，光照与构图主次清楚。但局部接触连贯尚不完整：四个张紧筒浮在拉索旁，未装入绳路。属于局部装配问题，未达到所有部件接触均连贯的完整要求，而非主体断裂或平面替代。"
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "工程已在新环境成功打开，具有可编辑对象；整体、岛底及解决遮挡的真实局部图片齐全。报告的实际相对图像路径、保存机位、对象索引及四臂、双结构环等公开数量核对可定位，并列出尺寸假设和实测记录。独立渲染与交付图相符。题面没有指定绝对尺寸，因此没有附加尺寸达标门槛。"
            }
          ],
          "passCount": 7,
          "partialCount": 2,
          "failCount": 0,
          "video": null,
          "poster": "assets/gallery_v3/text-T20/agents/deepseek_01.webp",
          "glb": "assets/gallery_v3/text-T20/agents/deepseek.glb",
          "glbKB": 1002.0,
          "cameraOrbit": "67.2deg 71.4deg 102%",
          "renders": [
            {
              "src": "assets/gallery_v3/text-T20/agents/deepseek_01.webp",
              "label": "01 deck overview"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/deepseek_02.webp",
              "label": "05 winch at deck"
            },
            {
              "src": "assets/gallery_v3/text-T20/agents/deepseek_03.webp",
              "label": "08 deck plan"
            }
          ]
        }
      ]
    }
  ]
};
