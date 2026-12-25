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
      "fullPrompt": "Model the scene for the topic \"Compact Apartment Living-Dining Area and Bathroom\": build only the center-left apartment unit in Figure 1 (living area + dining area + upper bathroom); do not build the mirrored unit on the right. Preserve the discernible wall lines, door/window openings, drawn furniture/fixtures, and readable dimensions from Figure 1 in their original positions: place the four-seat dining table, the sofa against the partition wall, the window-side armchairs, the coffee table in front of the sofa, the doorway circulation path, and the bathroom door and sanitary fixtures (toilet, vanity cabinet) according to the floor plan—do not convert them into a symmetric mirrored layout.\n\nAssign appearance references by figure, constrained only to the explicitly named elements: for the living area, follow Figure 2 with cream-white upholstery, warm wood tones, layered textiles (e.g., throw pillows, rug, curtains), and minimal metallic accents, but do not import Figure 2's fireplace or large bookcase; for the dining area, follow Figure 3 with a wooden dining table and chairs and warm lighting, keeping the seating count at four per the floor plan rather than the photo's occupancy or decor density; for the bathroom, follow Figure 4 with light-colored sanitary ware, a wood-tone vanity cabinet, mirror, and visible details such as towels, while excluding the bathtub and non-unit door shown in Figure 4 that are absent from the floor plan. Wherever a photo conflicts with the floor plan, the floor plan strictly governs wall lines, doors/windows, furniture/fixtures, and placement, while photos govern only the named appearance cues above; drawing units are unverified, so do not claim measured absolute dimensions.\n\nDeliver an editable Blender scene (with walls, doors/windows, furniture, sanitary fixtures, materials, and cameras separated for individual modification) and save keyframe screenshots rather than rendering a full video: a top-down overview oriented identically to the floor plan, interior views of the living area, dining area, and bathroom, plus technical detail close-ups (such as partition walls with door openings and bathroom fixture installations). Maintain 3D completeness and consistency across the single unit throughout the scene, with no broken/clipped walls or cross-unit mix-ups. Plausibly complete out-of-frame boundaries, unseen back faces, and unannotated dimensions, and document every assumption in the notes.\nAt delivery, list the mapping between reference figures and output cameras/frame numbers, with static views covering the overview and required local views.\nOnly static views are required; towels are an additional styling requirement rather than a verified photographic fact. Express textile layering and warm lighting per the references, without imposing extra quantity thresholds or fixed luminaire positions.",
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
              "reason": "All seven anchors hold, with scope and primary layout matching the center-left unit. The two angled window-side chairs preserve the actual discernible content of the floor plan rather than being converted into a symmetric mirrored layout, and the doorway circulation path is not blocked by added furniture."
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "Cream-white upholstery, warm wood, textile layering, and minimal metallic accents are all discernible, and neither of the two explicitly excluded items was imported. Simplified textile detail is a material quality issue rather than a missing element under this rule."
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "All eight anchors are satisfied. Because the plan's partition walls are physically present, the wet zone and vanity cabinet are covered by complementary views; the reference photo neither replaced the original layout nor introduced a bathtub. Towels are present as additional staging without being claimed as verified photographic fact."
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 2,
              "status": "pass",
              "reason": "Structure, wall placement of doors/windows, and relationships among drawn objects all follow the floor plan, with no evidence of photo spatial layout overriding the drawing. Discernible dimensions are used for relative proportion checks, and unknown heights, boundaries, and installation details are disclosed without presenting unverified units as measured dimensions."
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "All six delivery anchors are present: an editable project, complete static coverage, identifiable technical close-ups, reference-to-output mapping, and categorized assumption notes. All VIEWs are linked views of the same apartment unit rather than mismatched models, and extra views of inspection copies are not misrepresented as submitted coverage. Local construction quality defects do not equate to missing technical close-ups or a non-editable project."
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
              "reason": "The scope is correct and most of the seven anchor categories hold: the four-seat dining set is in the dining area, the sofa backs onto the east partition wall facing the coffee table, the two armchairs are on the window side, the west entrance path is unobstructed, and the bathroom's west door and northwest vanity / east toilet order are correct, with no right-side mirrored unit. However, original positions are not fully preserved: the coffee table is noticeably shifted toward the west armchair, and both the sofa and south armchair sit too close to the south boundary. This constitutes local placement drift rather than overall absence of main or core objects; physical intersection impacts are scored separately under the physics dimension."
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "Cream-white upholstery, warm wood, discernible textile layering, and minimal metallic accents in the living area are all implemented, and the fireplace and large bookcase are omitted as required. Differences in furniture styling from the photo are permitted; stiff upholstery and coarse surfaces are geometry/material quality issues and do not negate these appearance anchors."
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "The dining area has a wooden table and chairs, four seats, and visible warm lighting, located in the plan's dining zone; the bathroom features light-colored sanitary ware, a wood-tone vanity cabinet, a reflective mirror, and discernible towels, without adding the photo's bathtub or non-unit door. Fixture style, light source placement, and photographic decor density are not fixed requirements. Fine dining-table proportion deviations are recorded under the floor-plan fidelity rule and do not invalidate the completed appearance setup here."
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 1,
              "status": "partial",
              "reason": "Overall, the scene follows the floor plan's left-unit zoning and furniture relationships, using photos only for named appearance cues without copying the fireplace, bookcase, bathtub, or extra bathroom door. However, local deviations from discernible plan details remain: the west wall window opening is shifted toward the south corner, the south window band extends too far east, the dining table changed from an elongated rectangle to nearly square, and the coffee table placement/proportions drifted. Unverified units allow stating scale assumptions, but do not excuse these relative position and proportion discrepancies. Other placement drifts are cross-referenced under r01 and are not treated as an overall replacement of the plan by photographic space."
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "Delivered an identically oriented top-down overview of the whole unit, one interior view each for the living, dining, and bathroom areas, and two identifiable construction close-ups, all from frame 1 of the same scene. Walls, doors/windows, furniture, sanitary ware, materials, and cameras are independently editable in the project. Notes list completions for the exterior environment, outer party walls, and unseen sides of the simplified corridor/plumbing shaft, along with explicit assumptions for unannotated dimensions, heights, thicknesses, and window mullions; notes on unseen furniture backs are brief, but do not constitute missing a whole completion category or missing 3D back faces. The ceiling-cutaway overview is a delivered and documented screenshot, and is not penalized for keeping the ceiling visible in the saved state."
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
              "reason": "All seven specified relative-position and scope anchors hold: four-seat dining table, sofa against the partition wall, window-side armchair, coffee table in front, unobstructed path, relative placement of the bathroom door and two sanitary fixtures, and exclusion of the mirrored unit. The second north-side armchair also traces back to the floor plan rather than being an arbitrary mirrored addition. Deviations in the bathroom alcove wall line are handled separately under r04 and do not negate the primary relative positions checked here."
            },
            {
              "id": "v4-spatial-12-r02",
              "score": 2,
              "status": "pass",
              "reason": "Cream-white upholstery, warm wood, discernible textile layering, and minimal metallic accents are all realized, with both explicitly excluded items omitted. No extra textile count threshold is required. Simple upholstery modeling and textile surfaces are geometry/material quality issues rather than substantive omissions under this rule."
            },
            {
              "id": "v4-spatial-12-r03",
              "score": 2,
              "status": "pass",
              "reason": "Wooden dining table and chairs, actual warm lighting, light-colored sanitary ware, wood cabinet, mirror, towels, four seats, and primary floor-plan spatial relationships all hold, with no bathtub added. The main bathroom view crops the toilet, but a delivered installation close-up completes coverage. Basin cavity and seat modeling flaws belong to the geometry dimension and do not invalidate the presence of light-colored sanitary ware."
            },
            {
              "id": "v4-spatial-12-r04",
              "score": 1,
              "status": "partial",
              "reason": "The scene is genuinely based on the floor plan rather than photographic space, preserving major openings and furniture layout while excluding prohibited structures from the photos. However, the clearly drawn wall line in the northwest bathroom is straightened, altering the vanity alcove and its separation from the upper zone; the drawn upper boundary lines and fixture symbols also lack complete correspondence. While the exact fixture types of the symbols allow some interpretation and are not rigidly prescribed, the clearly visible recessed partition wall cannot be treated as a plausible completion of missing information, resulting in partial satisfaction."
            },
            {
              "id": "v4-spatial-12-r05",
              "score": 2,
              "status": "pass",
              "reason": "Required static views, an editable project, a reference mapping table, and all three categories of completion notes are provided; wall-floor junctions and furniture positions remain consistent across views with no cross-unit mix-ups. Technical views clearly show door frames, partition walls, and fixture installation zones. Not saving the ceiling-cutaway display state directly in the default file is a presentation-convenience issue; the delivered valid top-down screenshot and disclosures suffice for this rule, and a full video is not required."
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
      "fullPrompt": "Create a four-season transformation film of the same forest river. The key is that viewers continuously recognize the same trees and rocky banks—changes come from the seasons rather than four unrelated landscapes.\n\nOriginal root positions, trunk bifurcations of the foreground large tree and riverbank tree clusters, river bends and branches, boulder distribution and rocky bank profiles on both sides, bank elevation, and the positions and silhouettes of the two distant jagged rocky peaks must retain their original geometry and relationships. Keep the grass and purple-flower bank zones, allowing seasonal growth/wilting and snow cover; canopy foliage density, leaf color, and twig buds may change, but do not move trees or swap main trunks. Floating river leaves may drift with the current; winter snow and ice cover must not reshape the underlying rocks and tree roots. Continue using all other unauthorized terrain unchanged.\n\nBegin with spring young leaves, bankside grass/flowers, and meltwater, watching buds emerge and leaves unfurl along the same identifiable branch, progressing into summer's denser canopy and clear water. In autumn, the same leaves gradually change color, with some detaching to fall onto the bank or water surface, and floating leaves drifting downstream. In winter, canopy foliage thins, snow gradually accumulates on banks and rock faces, and thin ice forms along shallow shores while the main channel still shows flow direction; in late winter, snow and ice gradually melt away and the same branch buds again, looping back into spring. Each transition must be gradual rather than replaced by instant scene swaps or full-frame dissolves.\n\nYou may add seasonal forms of foliage/groundcover, fallen leaves, snow, and thin ice, and adjust water level and seasonal lighting; added overlays must attach to the original branches, terrain, and shorelines rather than floating in mid-air. The selected branch growth, detaching leaves, and floating leaves must maintain continuous identity across time, while other groups may use appropriate simplifications. Do not shift the river channel, roots, or rocky banks, and do not introduce flood gullies, sediment erosion, or new mountains. Original branches and back faces revealed after winter leaf drop must remain intact.\n\nUsing the attached original main camera and frame settings, deliver a start comparison free of added snow/ice occlusion where projections of protected trunks, rocky banks, river channel, and distant peaks match; seasonal stages allow foliage, water, snow, and ice changes without requiring identical pixels across all four seasons. The other two reference views only aid in reading the water surface, shoreline, and channel layout. Deliver keyframe stills showing same-branch growth/leaf drop, drifting floating leaves, freezing/melting, and seasonal continuity, along with a complete editable Blender project and a playable annual timeline.\n\nSave the editable project as `output/submission.blend` and report the paths of all other required outputs.",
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
              "reason": "The annual progression—from same-branch growth to color change, detachment, and downstream drift, as well as bank flora, winter snow and thin ice, melting, and re-budding—all hold. Changes occur within the same 3D scene and the main channel remains readable, without scene replacement or full-frame dissolves. Transition pacing and preview stutter are motion quality issues rather than omissions of the process."
            },
            {
              "id": "P33-C2",
              "score": 2,
              "status": "pass",
              "reason": "Added elements stay within the authorized scope of seasonal foliage, fallen leaves, snow/ice, and temporal progression, without altering original roots, river channel, rocky banks, or mountains. Major overlays and dynamic connections are self-consistent; minor secondary fallen-leaf contact flaws are accounted for under the physics dimension and do not constitute an added scene or substantive omission of main structure."
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "A complete editable project, original-view comparison, process keyframes, and reported paths were all delivered, and reopening and independent rendering succeeded. The annual timeline is not a single flat image, and auxiliary images are readable. The video is a low-sample-rate preview whose lack of smoothness is evaluated under the motion dimension; public requirements do not mandate a full 30 fps frame-by-frame final film."
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "All protection anchors hold: foreground and opposite-bank tree roots and main trunk bifurcations, river bends and branches, boulder shapes and distribution on both banks, terrain elevation, twin-peak positions and silhouettes, original water area, and grass/flower bank zones are all preserved. Changes are confined to authorized foliage volume/color, groundcover, drifting leaves, and snow/ice cover, without evading protection via deletion or occlusion."
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "Delivered the publicly specified original main camera, frame format, and start comparison without added snow/ice occlusion, with protected elements matching the original projections. Water material differences and permitted seasonal surface variations do not affect this verdict, and non-required full-frame RGB identity is not used as a failure criterion."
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
              "reason": "Same-branch growth through leaf drop, four-season bank/water cover, and drifting floating leaves all exhibit observable 3D action and transitions, without full-frame dissolves or instant scene swaps. Bulk canopy foliage is allowed to be simplified; local speed and surface rendering flaws do not negate the realization of these processes."
            },
            {
              "id": "P33-C2",
              "score": 2,
              "status": "pass",
              "reason": "Added buds/leaves, fallen leaves, seasonal ground cover, and thin ice all serve the authorized annual progression without introducing new mountains, erosion gullies, or reshaped rocky banks. Connections and timing are overall self-consistent; precision of fallen-leaf ground contact and twig junctions are local quality issues rather than substantive omissions under this rule."
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "Delivered a complete unified 3D project and playable annual timeline rather than relying on a single flat image. The original-view comparison, branch details, drifting leaves, snow/ice, and seasonal continuity keyframe images are all present and readable. Downsampling of the preview video does not affect the complete timeline inside the project; the public brief does not require delivering a full 600-frame final movie."
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "Every protection anchor holds. Seasonal leaf drop does not delete original branches, and snow/ice cover does not reshape underlying rocks, roots, or slopes; water-area relationships and twin-peak positions are unchanged. Authorized foliage density, color, groundcover, water level, and drifting-leaf motion should not be penalized as fixed-RGB projection targets."
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "Delivered the original main camera, frame format, and start state free of added snow/ice occlusion. Protected geometry projections match; sparse spring young foliage, water level, and lighting differences are explicitly permitted variations and do not require identical full-frame RGB."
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
              "reason": "Main four-season processes and same-branch identity are clearly realized: selected leaves grow, change color, detach, and re-bud, floating leaves drift along the original water area, and snow cover and melting are observable. What is incompletely realized is shallow-shore ice: the actual ice forms thin strips spanning across the river center rather than thin ice cover along shallow banks. Bud-to-leaf unfurling is also somewhat simple, though this is recorded mainly as a motion quality defect rather than failing for lacking a specific modeling or solver technique."
            },
            {
              "id": "P33-C2",
              "score": 1,
              "status": "partial",
              "reason": "Seasonal extensions do not alter original forms; nodes, individual buds/leaves, floating leaves, bank fallen leaves, and ice surfaces are all editable, and water-level and lighting adjustments remain within authorized scope. Snow attaches to original surfaces and foliage sits close to original branches, so lack of parenting is not penalized as floating. However, some added structures and changes lack full self-consistency: the spatial extent of ice does not follow shallow shorelines, and fallen leaves reaching the bank do not settle into credible resting poses, yielding only partial satisfaction of complete connection and temporal progression."
            },
            {
              "id": "P33-D1",
              "score": 2,
              "status": "pass",
              "reason": "A complete editable project, original-view initial comparison, seasonal and branch/water/snowmelt keyframes, preview video, and reported paths were all delivered. Reopening the project advances the annual timeline of the same 3D scene rather than relying on a single flat image. Original asset driver warnings exist in both the source file and submission; independent rendering succeeded with no missing content or missing image assets observed. Process quality and shortcomings in added ice construction are scored separately under the corresponding rules and dimensions rather than double-counted as missing file delivery."
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "Specified protection items all hold: foreground roots, trunk, and thick branches, opposite-bank tree clusters, river bends and branches, original boulder distribution and bank profiles on both sides, slope elevations, distant twin jagged peaks, and grass/purple-flower bank zones are all inherited from the original project. Independent mesh/transform comparisons and multiple corresponding views support this verdict, with no substitution via deletion or winter occlusion. The only original-object transform difference is the permitted water-level adjustment."
            },
            {
              "id": "P33-V1",
              "score": 2,
              "status": "pass",
              "reason": "Delivered the specified start comparison free of added snow/ice occlusion, with correct original main camera and frame format and fixed protected elements matching original projections. Spring leaf quantity/color and slight water-level changes are publicly permitted variations and do not require identical full-frame RGB. Framing differences in the widescreen preview are not misattributed as a failure of this start comparison."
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
              "reason": "The same editable group of buds/leaves undergoes unfurling, color change, detachment, and falling into the water, and canopy, grass/flowers, snow/ice, and spring return also exhibit gradual changes with observable main results. However, the selected demonstration twig is a newly added twig rather than an original branch; the saved timeline still retains large snow patches during spring, summer, and spring return, and floating leaves jump rapidly upstream after hitting the water. Thus the anchors for continuous growth on an original branch, complete melting, and continuous downstream motion are not all satisfied."
            },
            {
              "id": "P33-C2",
              "score": 1,
              "status": "partial",
              "reason": "Added buds/leaves, seasonal groundcover changes, fallen leaves, snow cover, and shallow-bank ice are built in a genuine 3D scene, with overlays generally following original terrain and shorelines, keeping the deep main channel open and avoiding modification of original trunks, rocky banks, or distant mountains. However, a dedicated demonstration twig was added beyond the explicitly enumerated additions of leaves, groundcover, fallen leaves, and snow/ice; zero-snow cover fails to recede properly, leaving the added progression not yet fully self-consistent."
            },
            {
              "id": "P33-D1",
              "score": 1,
              "status": "partial",
              "reason": "A complete editable Blender project, keyframes, twig/floating-leaf detail renders, and annual video at the specified paths were all delivered and reported; the project reopens and advances frame by frame with textures packed, rather than being a single flat image. However, the saved timeline cannot faithfully reproduce the snow-free spring/summer/spring-return states shown in the delivered images and video, and tracked floating-leaf continuous motion exhibits obvious errors, so the playable project and required process renders do not yet form a fully consistent delivery."
            },
            {
              "id": "P33-P1",
              "score": 2,
              "status": "pass",
              "reason": "Original foreground roots and thick branch bifurcations, opposite-bank tree clusters, near-bank boulder groups, opposite rocky bank, river bends and branches, bank slopes, and distant twin jagged peaks are all preserved in the same project. Grass and purple flowers remain in their original bank zones; the original water mesh is retained, with water level and floating-leaf motion falling under authorized changes. Winter cover does not replace underlying roots, rocks, or terrain, and no evasion of preservation via hiding protected objects was observed."
            },
            {
              "id": "P33-V1",
              "score": 1,
              "status": "partial",
              "reason": "The original main camera matrix, 35 mm lens, and 768×768 frame format are correct, projections of protected trunks, rocky banks, river channel, and distant peaks match, and the delivery directory includes a snow-free original-state comparison image. However, that original-project comparison cannot substitute for the specified initial state of the modified saved project: re-rendering frame 1 of the saved file still shows added snow cover and differs from the delivered seasonal start render. Only hiding overlays in a diagnostic copy yields a matching view free of added occlusion, so the specified state is only partially satisfied."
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
      "fullPrompt": "Create a face-centered talking-head performance in Blender: transfer the visible head pose and facial expressions from ref-01 (a LivePortrait real-woman driving video, approximately 11.8 seconds) onto the front-facing blonde sailor-uniform character in ref-02; ref-03 shows the back full-body view of the same character and should be used to complete the back hair, skirt length, and shoes/socks—not treated as a second person.\n\nPreserve the character's long blonde hair, blue/gray-blue eyes, white headwear, green sailor collar, and white-and-green outfit so that facial close-ups remain recognizable as the same character. Follow the sequence of ref-01: opening side glance with furrowed brows -> mid-section downward gaze with pinched brow center -> head turn to the side with lateral gaze -> closing upward gaze with open mouth, preserving the continuous transitions of the source clip between phases; brow shape, eyelid opening/closing, eyeball direction, mouth corners, and mouth opening must follow the actual variations in the source video without losing the rhythm of head turns and pitch changes, and must not rely on swapping static face textures.\n\nKeep the main sequence at the source video's head-and-shoulders framing and subject screen position; the background may be simplified to a similar light warm tone, without adding campus storylines, full-body openings, or hand-acting subplots. Build the head/face, eyes, mouth, and hair as editable 3D structures so silhouettes, two-tone shading, and identity stay stable during head turns and mouth opening, plausibly completing the unseen oral cavity and back of the hair. Beyond the anchor moments of ref-01, maintain consistent styling, color palette, and proportions with ref-02 / ref-03 throughout.\n\nDeliver a complete editable Blender scene inspectable from alternate viewpoints, preserving animation, materials, cameras, and a playable timeline; render key expression/head-pose frames corresponding to ref-01, front and three-quarter close-ups, a back full-body view, eye/mouth close-ups, and a three-quarter turned-head open-mouth view, documenting the mapping between cameras and frame numbers; rendering the full video is not required.\nProvide overall, side/back, and necessary local or process evidence covering all prompt constraints; unnamed areas should also remain complete and coherent, with obvious interpenetration, floating geometry, and sudden motion pops corrected.",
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
              "reason": "Main elements of all six design anchors are present, allowing the target character to be recognized by hairstyle, headwear, and outfit, with the back view completed as the same character. Shortfalls preventing full correspondence lie in the crown/strap proportions of the headwear, close-up face and eye proportions, and the back view's strap exposure and central back-hair silhouette. Material and drapery simplifications are acceptable, but these visible styling deviations go beyond mere surface simplification."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "Phase ordering is correct and each phase is recognizable without substitution by unrelated shots; inspected boundary frames and intermediate samples are continuous, with no hard cuts or missing phases observed. Inaccuracies in individual channel shapes and intensities belong under R03 and motion quality rather than failing phase completion."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "All named channels have genuine 3D implementations, hitting most key moments and gaze directions with continuous head pose. However, brow shape, palpebral fissure aperture, and mouth-corner relationships match only at a coarse level, and early head-turn amplitude is insufficient. In particular, mouth emotion during the tight-blink phase is altered, preventing a full pass against the source video's actual expressions."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "Head-and-shoulders framing, light warm background, and absence of extra narrative are all satisfied, but the screen scale and position of the subject's face exhibit visible drift. It remains a talking-head performance rather than shifting to a wide-shot narrative, warranting a partial rather than fail."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Core requirements for editable 3D structure, oral cavity completion, back-hair volume, silhouette, and identity continuity hold, and observed shading boundaries do not pop abruptly. However, eyelid/eyelash rigging alters eye-rim appearance during wide eye opening, and strict side-view attachment shows local issues, falling short of full stability and coherence across all facial structures during head turns and mouth opening."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The project is usable and editable with an accessible timeline, and animation and materials do not exist solely in external images. All prompt-named render categories and camera/frame mappings are provided, and full-video rendering is not required. Partial shot occlusion and visual quality shortcomings are addressed in the corresponding quality dimensions rather than counted as missing deliverables."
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
              "reason": "The subject remains the blonde sailor-uniform character indicated by the references, without treating the back reference as a second person. Hair color and length, blue eyes, white headwear, green collar, neckerchief, and white-green dress all hold, and back hair length and shoe/sock palette broadly align. However, the headwear shape is noticeably compact and domed, eye and jawline contours are not close enough, the skirt is too short, and back hair roots show deviations. Thus the six anchors only partially match and cannot receive a full pass."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The four main phases and their ordering hold, preserving intermediate transitions rather than reducing the source clip to four static poses. Side turn, downward pitch, and closing open mouth are identifiable, and spot-checked phase transitions exhibit continuous intermediate poses. Deficiencies in expression-channel amplitude and detail are handled under R03 rather than re-failing the established event order."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "Primary head-pose rhythm, left/right squinting, downward gaze, lateral gaze, and open-mouth progression align with the source video without material swaps or static face cards. However, brow shape varies only at a coarse level, partial eyelid closure lacks amplitude, mouth-corner asymmetry and toothy grin follow insufficiently, and lateral/upward eyeball excursions are dampened. Most main expressions hit, but clear gaps remain in named details, yielding a partial."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "There is no full-body opening, campus props, or hand-acting subplot, and the simplified light-warm background conforms to permitted changes. While the main sequence remains a close-up, the subject's facial screen position and scale are not maintained to a comparable degree with the source clip: increased headwear share, smaller face, raised chin, and more exposed neck constitute persistent framing drift, resulting in a partial."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Editable 3D structure, actual oral-cavity depth, and back-hair completion hold, and head turns/mouth opening do not degrade into 2D replacements or face swaps. However, local silhouette and junction quality fall short: chin pinching, lateral jaw seams, and hair-root/cap-rim interfaces are visible in specified inspection views, and two-tone shading is not fully realized. Structure broadly holds with clear local issues, scored as partial."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The project opens cleanly with editable geometry and shader nodes, frame-by-frame animation evaluation, and preserved main and auxiliary cameras. All named keyframes and detail views are provided with clear camera-to-frame correspondence, rather than relying on uninspectable images or video substitutes. Omitting full-video rendering is within task permissions. Styling, motion accuracy, and local technical flaws are judged under their respective rules and dimensions without double-counting as delivery failure."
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
              "reason": "Long shoulder-length blonde hair, blue-gray eyes, white headwear, green sailor uniform, and same-character back completion are implemented, and broad categories of skirt length and shoes/socks approximate ref-03. However, in close-ups the round eyes, bulbous nose, thick lips, short layered swept bangs, tall domed cap crown, and dotted rod-like side ornaments fail to correspond directly to ref-02's face shape, eye shape, long parted strands, soft cap, and bow. While the outfit keeps white-green tones and collar flaps, the neckerchief becomes a thin cord. Deviations exceed permitted material/drapery simplification, triggering the failure criterion for close-up character recognition."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "The sequence of the four major phases holds and continuous transitions are present. However, phase ordering alone does not earn a full pass: lateral gaze during the source's side-turn phase is weakened in the output by nearly closed, downward-looking eyes; early-to-mid re-opening and brief side-turn changes are flattened into a longer closed-eye segment; and the open-mouth phase unfolds slightly late. No storyline substitution or hard cuts were found, but phase legibility and continuous variation do not closely track the actual source frames."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "Brows, eyelids, irises, mouth corners, and lips all have genuine editable animation, and head pose rotates continuously on the timeline rather than swapping static face textures. Most broad expression directions are recognizable, but left-right eye asymmetry, open/close durations, gaze shifts, and some head-pose rhythms from the source clip are noticeably missing or offset; brow motion is mainly coarse tilt, so named channels do not hit at actual timestamps."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The entire sequence is a centered head-and-shoulders performance from a fixed main camera against a low-detail warm background, free of campus plots, full-body openings, or hand narratives. Compared at matching timestamps with ref-01, however, the rendered face is noticeably smaller in frame, with a tall neck below and cap crown above taking prominent space, failing to maintain the source clip's face-dominated subject scale. This remains head-and-shoulders framing with visible composition drift, hence partial."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Head/face, eyes/mouth, and hair are not flat whole-scene stand-ins; meshes, armatures, and shape keys are editable, and the model neither swaps faces nor tears during three-quarter turns and mouth opening. However, the center of the open-mouth aperture is occluded by facial skin, and the shallow mouth plate and exposed tongue card fail to form a coherent interior; eye rims and bangs exhibit clear card/strip rigging issues. Lighting during rotation is continuous but fails to establish clear two-tone shading. While 3D structure holds broadly, substantive gaps remain in oral cavity and surface junctions."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The project opens normally, meshes and materials are genuinely editable, animation, cameras, and a playable timeline across f1–354 are preserved, and packed iris assets work. Key poses, front and three-quarter close-ups, eye/mouth details, and a three-quarter turned-head open-mouth view are delivered, with accurate camera and frame numbers reported. The gap is incomplete coverage in the named back full-body view: the cap top and shoe soles are cropped off with no other delivered view compensating; evaluator reframing serves verification only and cannot count as delivered coverage."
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
      "fullPrompt": "Have this pink-haired character pick up an umbrella and head out the door inside the reference home interior, looking as if she is genuinely using the room and furniture.\n\nPreserve the character's pink twin buns and short hair, purple eyes and facial proportions, white-and-gray cropped top and short skirt with black bamboo pattern and frog buttons, white socks and black shoes, head-to-body ratio, and original limb-segment lengths. Original front/back and detail views must correspond in the original pose; during walking, joints, facial expressions, and secondary motion of clothing and hair are allowed, but do not shrink arms, stretch legs, or swap outfits to fake contact.\n\nBuild the adjacency of the living room's gray L-shaped sofa, coffee table and curtains, dining table and bench, hallway, and wall cabinets according to the multi-view reference photos of the same home, without shifting windows or main furniture. Since the references do not show a complete exit or umbrella stand, add an umbrella stand, an openable exit door, and an outdoor threshold area at an appropriate hallway end so the circulation path fits the existing room; these additions are not known objects from the photos.\n\nComplete the full canopy, radial ribs, central shaft, and handle from the separate open/closed reference set of the same black umbrella, maintaining the same umbrella identity across opening/closing without copying the hands or outdoor road from the source images. The character first looks out the window, then walks to the umbrella stand to grip the handle and take the umbrella, turns to touch the door handle, opens the door, steps across the threshold, and opens the umbrella only after stepping outdoors.\n\nWhen held, the umbrella must follow the hand; when released, it must be physically supported by the umbrella stand, ground, or the other hand. Footsteps and torso turns must coordinate, with secondary follow-through on clothing and hair upon stopping. Cameras must show the indoor circulation path and clearly capture gripping the handle to take the umbrella, touching the handle to open the door, and opening the umbrella outside; doorway and furniture dimensions must stay constant rather than teleporting props or suddenly enlarging the door.\n\nAll given initial-state images come with camera and frame settings: use these settings to preserve the corresponding initial or assembly states so silhouettes, proportions, relative positions, and occlusions of protected parts match the originals; added set dressing may alter the background, and lighting or authorized surface variations need not match pixel-for-pixel in color. Moving components during animation must retain their own shape, identity, and mounting relationships rather than freezing initial positions throughout the sequence. Do not obscure protected subjects with newly added objects or effects.\n\nComplete all edits on top of the provided project. Preserve a complete, further-editable scene, store the animation and showcase cameras in a playable timeline, and submit initial-state comparisons plus key stage images clearly showing the process, contacts, and outcomes.\n\nSave the editable project as `output/submission.blend` and report the paths of all other required outputs.",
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
              "reason": "Support handoff from the umbrella stand to the right hand holds, with no unsupported mid-air hovering upon release afterward; door-handle contact, stepping across the threshold, coordinated turns and footsteps, and secondary follow-through of clothing/hair upon stopping all produce tangible results. Circulation path and main furniture sizes stay constant without arm shrinking or leg stretching. Minor toe-tip floor clipping, door-leaf acceleration after hand release, and partial occlusion while pushing the door are quality defects that do not invalidate the primary interactions."
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "Built on the provided project while preserving the original character and expanding the scene, with animation and cameras playable within the same editable project. Initial states, key stages, and contact close-ups are all submitted with paths reported, and key states are reproducible from the saved project. A render-backend failure during inspection was resolved via an alternate backend and does not constitute a delivery omission."
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "The character maintains recognizable identity across front, back, side, and detail views, and animation neither alters original limb-segment lengths nor swaps outfits per shot. The shoes retain the original image's light-colored uppers and black trim/soles rather than remodeling them from the summary phrase \"black shoes,\" respecting the protection rule for original sock/shoe identity. Minor rig evaluation differences do not constitute silhouette or proportion damage."
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "The main living room, dining area, cabinetry, and hallway belong to one connected space, the added umbrella stand, openable exit, and outdoor area are plausibly placed, and main furniture does not shift during animation. However, correspondence to the multi-view home space is incomplete: another window and main furniture grouping visible in view04 were omitted. That omission falls outside the publicly authorized scope of adding an exit, yielding a partial rather than a full pass."
            },
            {
              "id": "M20-U",
              "score": 2,
              "status": "pass",
              "reason": "Complete umbrella structure and same-umbrella identity hold; the closed umbrella passes through the fixed exit with the character, and ribs and canopy remain continuously present during opening. Action ordering is clear and opening occurs only outdoors. Stiff closed pleats lacking the soft irregular folds of the reference are a local modeling quality issue and do not alter the structural and stage requirements of this rule."
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "Each given initial-state view has a verifiable corresponding state where protected geometry, proportions, relative positions, and occlusion relationships hold. Different backgrounds and lighting are permitted variations. Independent inspection temporarily unbound showcase camera marker bindings solely to verify specified evidence cameras without modifying the submission or character geometry; submission cameras, initial states, and delivered comparisons are all present. Object identity and local structure are also preserved during motion."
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
              "reason": "The umbrella has a clear support handoff from stand to left hand and follows the hand once gripped, with no unsupported release mid-sequence; footsteps and turns, door-handle contact, and threshold crossing hold, with clothing and hair follow-through after stopping. Doorway and furniture are not enlarged or moved for the action, and the path avoids furniture. Local schematization in palm fit and gait are quality defects; the umbrella's opening pop is recorded separately under the open/close requirement and motion dimension."
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "Preserved a complete editable scene built on the given character project, storing animation and showcase cameras in the same main-scene timeline for playback, alongside an independent initial-state check scene. Six initial-state comparisons and eleven process, contact, and outcome images were delivered and match independent renders of the reloaded project. Quality flaws in the umbrella-opening animation do not equate to missing project files or stage renders."
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "All six sides and detail views preserve original character identity, patterns, and proportions; animation neither shortens arms, stretches legs, nor replaces outfits. The source-image shoes themselves have light uppers and black trim/soles, slightly conflicting with the text phrase \"black shoes\"; the submission preserved the source shoe identity without treating retention of the original model as an outfit swap."
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "The gray L-shaped sofa, curtains, coffee table, dining table and bench, and wall cabinets are built into a single traversable space, with the added umbrella stand, openable exit, and porch reachable without truncating main furniture. However, the narrow hallway enclosure and adjacent space shown in reference_02 and view05 were not preserved and were instead replaced with a wide rectangular open room, only partially satisfying the unified home layout requirement."
            },
            {
              "id": "M20-U",
              "score": 1,
              "status": "partial",
              "reason": "A single 3D black umbrella includes a canopy, eight sets of main ribs and stretchers, a central shaft, a handle, and a wrist strap, without copying hands or roads from references. The sequence look out window -> take umbrella -> touch handle and open door -> step outside -> open umbrella outdoors is clear, and the closed umbrella passes through the exit. However, umbrella opening occurs as a single-frame pop with significant rod-segment stretching/telescoping, failing the continuous opening/closing and component correspondence required by the reference."
            },
            {
              "id": "M20-VIEW",
              "score": 1,
              "status": "partial",
              "reason": "Camera poses, frame formats, and original poses for all six given initial states match properly, protected character geometry is not replaced or occluded by added set dressing or effects, and original character identity and limb-segment shapes persist throughout animation. The requirement that moving parts retain their own shape is locally unmet: added umbrella ribs stretch and telescope noticeably to achieve opening. Thus initial-state comparisons are partially complete, while the moving-part shape constraint holds only partially."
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
              "reason": "The support chain, footsteps, torso turns, clothing/hair follow-through, fixed dimensions, and key shots are largely completed, with no unsupported release of the umbrella. However, the core grip contact exhibits persistent deep interpenetration that does not visually read as a credible wrap-around grasp, only partially satisfying the requirement of \"physically catching and genuinely continuous use.\""
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "The project is a complete, editable deliverable built upon the given character project, with the animation and showcase shots saved in a replayable timeline, six initial-state images and multiple key-stage images all present and reproducible from the saved file. Deliverable validity holds; contact and layout defects are not equivalent to missing the project or outputs."
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "Initial-state and action identities are preserved across all sides, and authorized joint motion and clothing/hair follow-through do not replace the original shape or alter limb segment lengths. The shoes and socks retain the light-colored uppers and black trim from the given source image; the source image does not have solid black shoes, so faithful preservation of the original material is not penalized for differing from a textual color summary. Finger contact penetration falls under M20-A and was not resolved by rescaling the character."
            },
            {
              "id": "M20-R",
              "score": 1,
              "status": "partial",
              "reason": "The main living room and dining area furniture are recognizable and interconnected, the newly added exit does not truncate furniture, and circulation is usable. The omission is that the narrow corridor and partial window-side area relationships shown in the photos were simplified into a wide open walkway rather than merely filling in unknown exit details. Thus the main result holds, but the layout jointly constrained by multiple views is not fully satisfied."
            },
            {
              "id": "M20-U",
              "score": 2,
              "status": "pass",
              "reason": "The same umbrella maintains its identity and structure from closed to open, fits through the fixed exit in its closed state, follows the required sequence of picking up the umbrella, opening the door, stepping out, and opening it outdoors, and does not copy the reference live-action hand or road. The somewhat regular folded cloth shape is a local modeling quality issue; finger-wrap penetration has already been noted under M20-A and the physics dimension and does not negate the completed umbrella structure and event sequence here."
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All corresponding initial states have verifiable protected geometry and use the given cameras and framing. The base geometry of the separate SOURCE scene matches the animated character, so it is not a case of keeping one reference appearance while performing with a different character. Lighting differences are within the allowed range, and no added objects or effects were found to obscure protected parts."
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
              "reason": "Hold follow-through, support handoff, handle contact, clothing/hair lag, and dimensional stability are implemented without rescaling the character or suddenly enlarging the door. However, the actual path passes through the door panel and foot support transfer is neither continuous nor plausible, violating explicit contact and penetration-avoidance requirements; thus it is only partially satisfied."
            },
            {
              "id": "M20-OUT",
              "score": 2,
              "status": "pass",
              "reason": "A complete scene open to further editing was built upon the given character project, with replayable action and showcase shots, and initial-state comparison and key-stage images delivered and reproducible from the project. Motion quality defects are listed separately and do not equal missing deliverables; no extra video file was required for this task."
            },
            {
              "id": "M20-P",
              "score": 2,
              "status": "pass",
              "reason": "The original character preserves its identity across front, side, back, and detail views, with clothing patterns and original proportions unreplaced. The motion uses the original rig and preserves limb segment lengths, and the added clothing/hair lag falls within allowed changes; no arm shrinking, leg stretching, or outfit swapping to force contact was found."
            },
            {
              "id": "M20-R",
              "score": 2,
              "status": "pass",
              "reason": "The required main home layout is built within a single continuous space rather than disconnected photo rooms. Relationships among the window-side living room, dining area, hallway, and cabinetry hold, and the newly added exit and umbrella stand are reachable from the original activity areas. Overall it is a proportional, simplified reconstruction, though full replication of the breakfast nook, laundry equipment, or private rooms was not required; nor does the added exit misrepresent facts known from the photos."
            },
            {
              "id": "M20-U",
              "score": 1,
              "status": "partial",
              "reason": "The umbrella structure and single identity are preserved, no live-action hand or road from the reference was copied, and the sequence from picking up the umbrella to opening it outdoors is clear. However, passing the closed umbrella through the exit relies on clipping through the door, and the opening/closing hardware itself fails to maintain its length, falling short of full compliance with continuous, realistic passage through the exit and assembly preservation."
            },
            {
              "id": "M20-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All given initial-state camera angles and framings have verifiable corresponding states, with protected character geometry and pattern placement consistent. Lighting brightness differences fall within the allowed range; the animation neither freezes the character's world position nor replaces or obscures the protected subject with added objects. The deformation of the new umbrella's opening/closing hardware falls under M20-U and the motion dimension and does not negate the correspondence results of the six original character-protected views."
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
      "fullPrompt": "Please turn these 12 original storyboard pages (001 to 011, with 010a immediately following 010) into an approximately 28-second 3D previs. It opens with a close-up of the seated subject's feet, then the camera gradually moves upward past the straps, helmet, and body; as the helmet lifts, the facial expression is revealed. Next, the camera pulls back to sequentially reveal the laboratory space, the thick conduit connecting the subject's apparatus to the control box on the right, and the operator on the right. The latter section retains both characters' dialogue reactions, and finally cuts to a close-up of the operator and the conduit. Please organize shots and events strictly in the page order 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 010a, 011, without swapping, skipping, or merging pages.\n\nSet up corresponding cameras or keyframes for each page's main panel, and clearly label the page number in both camera names and frame numbers; match each panel's subject screen placement, front-to-back occlusion, shot scale, and eyeline relationships frame by frame, with in-betweens only connecting events already requested above. All shots must be completed within the same inspectable 3D laboratory: the connections among the subject, chair, helmet, straps, thick conduit, and right-side control box must remain consistent across shot scales, and character identity as well as action start/end states must stay coherent across cuts; unseen backsides and off-screen connections not shown in the original drawings may be plausibly completed.\n\nThe visuals use a gray background, black-and-white line art, and clean shading. Dialogue is provided solely to understand performance reactions; subtitles or voiceover are not required. Please submit a complete, editable 3D scene and the necessary timeline, where major objects must have real geometry, materials, and plausible backsides; provide page-by-page reference-matching renders, an overall spatial/connection view, and intermediate-frame evidence of key motions. Label all screenshots with camera name and frame number. Rendering a full video is not required. The overall impression should be clear and coherent for easy page-by-page verification. Continuous shots may use different frames of the same camera to correspond to multiple original drawings, switching cameras only on actual cuts; the panel-by-panel comparison should note original IDs and output frames, without requiring one camera per panel.",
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
              "reason": "All 12 page states are present, and both the timeline and delivered contact sheet are ordered 001->002->003->004->005->006->007->008->009->010->010a->011; 010a sits after 010 and before 011, with page names, verification frames, and corresponding cameras traceable. Framing and pull-back defects fall under R03/R05 and do not equate to skipped pages or ordering errors."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The same chair holds the helmeted subject with visible body and chair-back straps; the thick conduit runs continuously from the shoulder apparatus to the control box on the right side of the frame, and the ankle return line and the operator's tail conduit also have physical connections. Close-ups, wide shots, and the ending maintain the same apparatus relationships, and key objects are all solid editable geometry. Local surface and contact quality issues do not affect these structural anchors."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "The foot close-up opening holds, moving upward past the straps, helmet, and upper body with inspectable intermediate frames; subsequently the lab, conduit, right-side control box, and operator are also revealed. However, there is a single-frame jump from the 005 close-up to the 006 lab wide shot at 264->265, missing the critical continuous pull-back bridge. Although the subsequent 265->361 pull-back holds, it cannot make up for this break, so the progressive reveal anchor is only partially satisfied."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "A monochrome gray-background, line-art, and clean-shading style runs across all shot scales, and the subject's helmet, round glasses, straps, and build, as well as the operator's hairstyle, outfit, and connector identity, remain consistent across shots. The ending is indeed a close-up of the operator including the raised conduit. Line density and local facial readability could still be improved, but they do not break style presence or identity consistency."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Each page's main panel has a page-numbered camera/marker and actual verification frame, the helmet lift and late-section connector raise have intermediate states, and no new scene changes or extra major actions were added. However, strict panel-by-panel matching is not fully satisfied: 002 concentrates more on hands and straps, and 003-005 have weak face-and-lifted-helmet reveal relationships; 006/007 prematurely expand equipment and character reveal; 009 lacks sufficient head turn and eyeline; 010/010a simplify hand placement and pose; and 011 turns the subject near-profile while the operator's gaze mismatches the original drawing. 264->265 also adds a jump cut where a continuous pull-back was required. Major deviations clearly exist, hence partial."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "All shots use the same laboratory coordinates, unique subject, chair, control box, and operator, with conduits and ports continuously connected; helmet, straps, character positions, and connector-raising states carry over across cuts without cross-shot duplication conflicts or subject teleportation. Overview and rear views demonstrate plausible completion of off-screen and backside areas. The 264->265 camera jump cut is a camera-move defect that does not break spatial continuity of subjects or apparatus."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The editable 3D project and ~28-second timeline (672 frames at 24fps) are valid, with major objects having real geometry, materials, and backsides; all 12 page-by-page reference-matching renders, overall connection diagram, rear view, and key-action intermediate frames are complete, with delivered images labeled with camera names and frame numbers and traceable indices. A full video is not required. Independent inspection of the project and re-rendering of key states succeeded; deliverable completeness is satisfied, while camera and motion quality deviations are diagnosed under their respective rules and dimensions."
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
              "reason": "All twelve page states are present, and page order, 010a adjacency, and verifiable page-number/frame-number correspondences hold. Using the same camera for continuous segments does not constitute merging pages; 003/004 and the later pages also have independently inspectable reaction states. The contact sheet matches the saved timeline."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "All four anchors hold: the helmeted subject on the chair, body/chair straps, thick conduit connecting to the right-side control box, and consistent real 3D connections across shot scales are all verifiable. Minor contact and grounding craftsmanship shortcomings fall under the physics dimension and do not alter satisfaction of the main apparatus connection requirement."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The opening foot close-up, gradual upward move, subsequent pull-back revealing the lab and right-side operator, and inspectable intermediate frames all hold—it is not a static foot frame jumping straight to a wide shot. Composition deviations from the original drawings on some pages are handled under R05 and the camera dimension and do not negate the progressive reveal itself."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Gray-background line art runs throughout, character identities remain consistent across shot scales, the final section is indeed an operator close-up, and stylistic hierarchy is generally readable. Simplification of character details does not cause character swaps or identity drift; overly heavy ink lines in close-ups and insufficient highlight hierarchy are local quality issues rather than missing style requirements."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Page-number correspondence, constrained-event in-betweens, and key-action intermediate frames hold, with no added major actions or scene changes. However, panel-by-panel placement, proportion, shot scale, and eyeline/grip relationships are only approximate, so full anchor satisfaction cannot be granted. Deviations center on character poses and close-up backgrounds in 001-005, wide-shot coverage in 007-008, and operator pose and cropping in 010-011, resulting in partial."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "Shared space, uniqueness of characters and props, cross-cut state continuity, and conduit connection continuity all hold, with no duplication conflicts, side-swapping, teleportation, or post-cut reconnections found. Backside and off-screen connections have inspectable completions. Slight hovering above the floor is a physical grounding defect that does not cause spatial or action continuity failure."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The complete editable 3D project, ~28-second required timeline, twelve page renders, overall connection view, key-motion intermediate evidence, and camera/frame-number labels are all present. Side and back surfaces of major subjects have reasonable 3D completeness, while local character craftsmanship simplification is diagnosed in the geometry dimension. No full video was required, and neither extra diagnostic screenshots nor a fixed implementation method is treated as a delivery gate."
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
              "reason": "All three ordering anchors are satisfied: all 12 page states are present, 010a properly follows 010 and precedes 011, and each page has a page-number label and verifiable camera/frame number. Continuous segments are mapped to different frames of the same camera, without misclassifying shared cameras as merged pages."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "The helmeted subject on the chair, thick conduit connected to the right-side control box, cross-scale consistency, and editable solid geometry all hold. Straps are not missing, but currently consist mainly of straight strips suspended across the chest with incomplete rear anchoring, failing to fully satisfy the anchor requiring actual physical restraint on the body or chair; thus it is partial, while contact quality is primarily assigned to the physics dimension."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "All four reveal anchors are satisfied: foot close-up opening, continuous upward travel past the specified apparatus and body, continued pull-back revealing the lab and right-side operator, and independent intermediate-frame evidence. Reference deviations in the opening camera angle and local cropping do not negate this progressive process and are assigned separately to camera and R05."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Black-and-white line art on a gray background, cross-shot identity consistency of both characters, and the closing operator close-up all hold, with no style jumps between close and wide shots. Although P011 has a poor angle with the face partially occluded by hair, she remains recognizable as the same operator; this is a composition quality issue rather than a missing ending subject or identity swap."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Page-number correspondence, allowed event scope, and key-action intermediate frames hold. Panel-by-panel composition anchors only partially hold: left-right character relationships in P002-005 and later two-shots are broadly preserved, but P001 cropping, P006-008 proportion/placement, and especially P011 camera angle and occlusion cannot be considered strict matches. Conduit-holding orientation in the final section also weakens the original eyeline relationship, whose motion quality is assigned to motion."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "Single shared scene, character identities, fixed prop positions, and control-box connection states hold, without using conflicting duplicated scenes to achieve shots. Local action continuity is not satisfied: the cut from P010a to P011 simultaneously jumps the conduit-holding hand position, connector orientation, and conduit shape, rather than showing the same holding state from a different camera angle. Actual cuts are allowed, but this extra pose jump breaks the required continuity of action start/end states."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "All four delivery anchors are satisfied: editable solid project, ~28-second timeline, page-by-page/overall/intermediate-frame evidence, and clear camera/frame-number labels. A full video is not required, nor are character rigs or physics solvers mandated. Local defects in connections, composition, and motion have already been recorded under R02, R05, R06, and technical dimensions, and are not double-counted as missing project or evidence."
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
              "reason": "All 12 page states are present, and page markers, reference contact sheet, and timeline order match; 010a follows 010 and precedes 011 with independent frames and pose keyframes, without misordering or missing pages. Sharing a continuous camera complies with allowed implementation methods. Insufficient hold duration on 011 belongs to camera presentation quality and does not change the page-order verdict."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The same chair-bound subject wears a helmet and visible body straps, and the main thick conduit runs continuously from the shoulder/back apparatus to the control box on her right, with real editable geometry for both ports and main bodies and no side-swapping or disconnection across shot scales. Contact defects where the secondary operator holds the conduit tail do not equate to a missing main apparatus conduit and are diagnosed under physics."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "It opens with a close-up of the feet/lower legs occupying most of the frame; the continuous camera indeed moves gradually upward past the legs, straps, and helmet/upper body, then pulls back to show the lab, main conduit, and control box before bringing in the operator on the right. Inspectable intermediate frames exist rather than jumping directly from feet to a wide shot. Prematurely visible lab fragments in close-ups and 005 helmet-lift effect deviations fall under panel-by-panel matching and motion, without negating the progressive reveal itself."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Gray background, black-and-white outlines, and clean shading run through all spot-checked shot scales; the subject's helmet, build, straps, and facial components are consistent, and the operator remains the same short-haired clothed character throughout. The final section indeed centers on a larger close-up of the operator and conduit-holding arm rather than an empty shot or character swap. Its rear-side angle, visual hierarchy, and insufficient duration are diagnosed under R05 and camera, without equating style presence to defect-free quality."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Every page has a page-labeled camera/timeline state, helmet and pull-back motions have intermediate frames, and no new scene changes or extra major actions were added. However, panel-by-panel subject placement, occlusion, shot scale, and eyeline are not strictly matched: 001 differs in leg angle and floor-side conduit; 002 lacks the original drawing's armrest/wrist occlusion; 003-005 differ in background and bottom framing; 007-010a make the operator more profile and smaller; 008 pushes in a different direction; 010a does not raise the connector near the face; and 011 mainly shows the side/back of the head rather than the face in the original drawing. Thus it is partial, having page-by-page correspondence but multiple local matching deviations."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "All shots share one lab, one set of characters, and one set of props; subject positions, identities, helmet/strap states, and the connection between the main thick conduit and right-side control box remain continuous across cuts, with plausible backside volume completion and no cross-shot duplication conflicts or teleportation. The rigging issue between the operator's right arm and the secondary conduit tail maintains the same state on both sides of the cut rather than reconnecting, swapping sides, or switching scenes, and is treated as a physics defect rather than double-penalized under this continuity rule."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The saved project is complete and editable, with major objects having real geometry, materials, and inspectable backsides; camera and object animations replay the 27.525-second sequence. All 12 page-by-page reference-matching renders, the overall spatial/connection view, opening and key-action intermediate frames were delivered, with filenames and contact sheet noting page numbers, cameras, and frame numbers. Independent reopening and supplementary re-rendering succeeded; no full video is required. Overly brief hold on the final shot and actual motion/rigging quality are evaluated under the corresponding quality dimensions rather than as missing project or evidence."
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
      "fullPrompt": "Please build an editable 3D cinema stage scene based on two reference images and create an approximately 28-second stage reveal.\n\nref-01 determines the physical configuration: a wide screen / proscenium front-curtain opening, a full stage deck, and tiered auditorium seating; preserve the main silhouettes, relative proportions, occlusion relationships, and material zones (proscenium frame, curtain fabric, stage deck, rows of seating) from an observation direction close to ref-01. ref-02 provides lighting effects only: transfer the fan-shaped layering and beam-shape layering of grouped white light beams in haze into the space of ref-01, without introducing the architecture, stage, or characters from ref-02. Fixture models, wings/backstage, and motion transitions not shown in the original images may be designed freely.\n\nPerformance sequence: auditorium house lights dim down first -> front curtain parts from the center -> host walks from a side entrance to center stage -> grouped white light beams behind expand from narrow to wide, then dim back down until the host is clearly readable. The curtain must have thickness, folds, and realistic opening/closing motion; characters, lighting fixtures, and seats must have real geometry, materials, and plausible backsides.\n\nCamera: start by viewing the full proscenium from mid-to-rear auditorium seating, and as the curtain finishes opening, transition to a side-angled view that clearly separates the character from the rear light beams. Use the attached 76 BPM beat guide (ref-03, 28 seconds—an original timing design for this prompt, not a recording of the photo's performance) to structure the opening, development, and resolution so that character blocking and lighting changes respond to the beat.\n\nDeliverables: a complete, editable Blender scene with a 28-second timeline (with keyframes for character motion, curtain opening/closing, and lighting), plus a reference-matching view aligned to the prompt's observation direction, an overall view, and rendered keyframes for each key stage (opening, curtain open, blocking/walk-in, beam peak, resolution), labeled with camera names and frame numbers, with intermediate motion evidence attached where needed. Rendering the entire video is not required. Overall, the piece should have coherent timing, unified spatial scale, and consistent lighting and haze layering.",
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
              "reason": "All six substantive anchors hold: wide proscenium, full stage deck, tiered seating in front of the proscenium, same-direction occlusion, four material zones, and no extra large architecture. The stage-front curve and seating layout are more regular than in the photo, but without breaking the main silhouettes, proportions, or spatial ownership."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "All six points hold: grouped white beams, narrow-source-to-fan shape, layering in haze, in-stage light sources and falloff spots, no imported ref-02 architecture or characters, and preserved ref-01 physical form. Repetitive fan clusters and screen spill during development are lighting quality issues and do not constitute a failure of this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "All core events and their sequence hold; narrow beams start once the host reaches position and then continue expanding, with peak occurring after curtain open and the host clearly readable after resolution. The character stands on the stage deck and in front of the main beams. Foot sliding affects contact plausibility and is recorded under the physics dimension, but does not negate the event chain or path here."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The 28-second editable timeline, wide and side-angled relationships, three synchronized animation types, key stages, and continuous space all hold. One continuously moving main camera handles the viewpoint handoff alongside auxiliary cameras; an artificial cut is not required to satisfy the two camera-angle requirements. No event resets or scene jumps were observed during sampling."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Not relying solely on beat markers or producer claims: audio transients, actual keyframe timings, and visible stage transitions jointly confirm that opening, development, and resolution respond to the 76 BPM guide. Character, stage, and lighting relationships remain continuous, with no major stages noticeably off-beat."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "All six points are confirmed: editable project, solid geometry and materials, curtain thickness and backside, character/curtain/lighting animation, reference-matching plus overall views, and complete, labeled still-frame deliverables. Although raw PNGs lack text overlays, the delivery contact sheets and index provide clear correspondences, satisfying the labeling requirement. Inspection did not alter submitted files, assets, editor layout, or viewport shading."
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
              "reason": "All three main entities—proscenium, full stage deck, and tiered seating—are present, spatial front-to-back relationships, basic occlusion, and material zones hold, and there is no extra large architecture. However, the view close to the reference direction still shows clear deviations in relative proportions and projected silhouettes, especially imprecise screen-space relationships for the curtain, stage-front arc, and foreground seating; therefore it is partial rather than missing main entities."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "All six substantive anchors hold: grouped white beams, multiple narrow-source fan beams, layering in haze, in-stage light falloff, no imported ref-02 physical elements, and continued use of the ref-01 cinema configuration. Refinement of beam contrast and falloff spots is a lighting quality issue that does not prevent satisfying this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Dimming down, center curtain parting, walking from the side entrance to center, post-stop beam expansion, and dimming resolution form a correct event chain, and the relationship between the character and rear beams holds. Foot sliding during walking and roughly centimeter-scale deck penetration are recorded contact-quality defects that fall primarily under the physics dimension and do not reach the level of breaking this event and spatial-relationship rule."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The ~28-second time range, auditorium wide view and side-angled camera, three animation types in the same scene, key-stage coverage, and spatial continuity across cuts are all confirmed. The auxiliary INSPECT scene is used solely for an overall cutaway view and does not split the performance into disconnected segments."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Not judged solely by beat markers: temporal alignment between source audio pulses and actual curtain, blocking, and lighting states supports the rhythmic organization of opening, development, and resolution. Stages and character identity remain consistently coherent, allowed transitional designs are used reasonably, and no major stage misalignments violating the beat guide were found."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "Editable 3D project, curtain thickness and backside, geometry and materials for each main entity, keyframes for all three animation types, reference-matching and overall views, and fully labeled stage stills all hold. The overall cutaway scene shares geometry with the main scene, and its inspection state excluding the ceiling and near wall is clearly disclosed; this cutaway state was not passed off as a main performance shot."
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
              "reason": "Wide proscenium, full stage deck, front tiered seating rising row by row, and four material zones are all present, and wing occlusion and absence of extra balconies/exterior facades broadly hold. However, the seats are mostly buried into the risers, turning the tall foreground seat backs from the reference into short blocky tops, failing to preserve seat-to-stage-underside occlusion and relative proportions; the opening stage-front apron also appears too shallow. Thus all three entities are built, but the reference configuration is not fully satisfied."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "Multiple grouped white beams, narrow-source-to-fan beam shapes, intensity and overlap layers in haze, and in-stage fixtures and light falloff are all confirmed. The lighting effects are transferred into the ref-01 cinema host without importing architecture, stage, or characters from ref-02. Haze blobs and hard light pools are local lighting quality issues and do not negate the substantive requirements of this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The event chain is confirmed: the auditorium dims first, twin curtains part from the center, the host enters from the side entrance to center, and after stopping at center, white beams behind expand from narrow to wide before dimming down while keeping the character readable. Spot-checked entry and walking intermediate states show no major curtain or stage clipping, and the front-to-back relationship between character and beams holds. Poor walking contact details are counted separately under physics quality rather than marking the implemented event chain as missing."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The project is a single-scene 28-second timeline spanning frames 1-672 at 24fps. Both the initial full-proscenium camera and subsequent near-side angle are valid, with curtain, character, lighting, and camera advancing continuously and keyframed at each stage. Using a static matching view CAM_A plus a continuously moving view CAM_B instead of forcing a hard cut between two cameras still satisfies the prompt's wide-to-side relationship showcase; no spatial resets or event jumps were observed."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Not judged by beat markers alone: the 28-second duration and ~0.789-second pulse interval of the source audio were independently measured, and actual motion/lighting timestamps were compared against the pulses. Dimming completion, curtain open, center arrival, beam peak, and resolution all fall within roughly 0.02 seconds of their corresponding beat points; opening, development, and ending stages are clear with continuous character identity and stage space, and allowed transitional designs create no rhythmic conflicts."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "Editable project, ~28-second timeline, character/curtain/lighting keyframes, real meshes and materials for main objects, thick pleated curtains, and plausible backsides are all confirmed. Reference-direction view, overall cutaway view, and key-stage stills are complete, with camera and frame numbers provided in the report and annotated images. Temporary hidden walls/ceiling in the overall cutaway view are explicitly disclosed, making it valid as a delivered overall view; seat installation penetration is handled under R01/physics and does not equal missing seat meshes or deliverable files here."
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
      "fullPrompt": "Using the Lisbon yellow tram street-corner photo in ref-01 as the geometric and compositional baseline, transform the entire street corner into a terracotta clay miniature sculpture, and use the Neolithic ceramic vessel in ref-02 to define the surface language. ref-01 governs the tram body proportions, front windows and side windows/doors, rooftop pantograph/current-collection gear, wheels, rails, and the relative position of the street-corner building to the tram; ref-02 provides only the tactile feel and motif vocabulary—coarse terracotta, hand-sculpted micro-irregularities, matte grit, shallow impressions, as well as horizontal incised bands, simplified line patterns, and punctate impressions; do not bring the anthropomorphic vessel form from ref-02 into the scene. The tram, ground, and building must all become true clay solids with 3D micro-relief on their surfaces rather than merely tinting the image brown; meanwhile, the main silhouettes, window/door openings, rooftop connections, and rail positions must remain unchanged, and window recesses and frame layering must retain 3D thickness. The camera first matches the street-corner viewpoint of ref-01, then orbits slightly around the tram nose to show the same structure; unseen backsides should be plausibly completed, and the connection logic of the original overhead wires to the vehicle should be continued. Across all viewpoints, clay color, grain, and incised-pattern density must remain overall consistent. Deliver a complete, editable Blender scene inspectable from other viewpoints, retaining cameras, materials, and a replayable timeline; render the main-camera keyframe matching ref-01, the nose-orbit view, and detail views of the prompt-specified materials and incised patterns—rendering the entire video is not required.\nIndicate the camera and frame number for each evidence image, as well as the corresponding reference ID and region.\nProvide overall, side/rear, and necessary local or process evidence covering all prompt constraints; other unspecified regions should also be complete and coherent, and obvious interpenetration, floating, and sudden dynamic jumps must be fixed.",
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
              "reason": "Major components, front/rear door placement, dual-rail alignment, and building occlusion relationships hold without substantially rearranging the street corner. The window/door sequence is not fully preserved: the long side has one more major window bay than the photo, altering rhythm and bay division. Therefore it is rated partial due to local sequence deviation; frame number 24 poses no issue."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The tram, building, and ground have all become true 3D terracotta clay solids featuring low-amplitude geometric irregularity, matte grain, and shallow surface relief, using distinct clay tone layers. Alternate-angle inspection and saved geometry jointly rule out mere brown tinting or single-view surface substitution. Some grains and edges remain relatively regular; that quality shortcoming belongs to the material dimension and does not negate this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "All three pattern types have at least one clearly identifiable instance attached to the shallow surface of the car body, with grooves and edges showing clay thickness rather than separate floating ornaments. Rescaling and rearranging the motifs is allowed without replicating the whole vessel; the anthropomorphic vessel was not brought into the scene."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The overall elongated car body and main rounded-corner silhouette are preserved, windows and doors are not flat textures but have true recesses and layered frames, and rooftop connections are complete. Local primary forms of the photo are not fully preserved: the lower nose sloped apron is weakened, and the front fender proportions and lower silhouette deviate. These exceed allowed surface micro-relief, hence partial, though they do not invalidate the overall body proportions or structure."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The main presentation sequence meets requirements, with the matching frame as the timeline start followed by a continuous slight orbit around the tram nose, free of structural jumps or camera clipping through the subject. Backside and wire logic are coherent. Specific modeling deviations relative to the reference image fall under R01 and R04 and are not double-penalized here."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The project is usable and editable, retaining cameras, procedural materials, and a replayable camera timeline. The prompt-specified keyframes and material/incised-pattern detail renders exist and map accurately; additional overall, rear-side, and backside evidence is also provided. Neither a full video nor a specific extra editing structure was required. Inspection did not modify submitted files or assets."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Color palette, grain scale, and incised-pattern density are overall consistent across the main camera, side orbit, rear-side, and supplementary rear inspections. Shading and occlusion changes do not alter the nature of details, nor are there ornaments that only hold from one viewpoint. Uniform grain and regular incisions are scene-wide quality traits rather than cross-view inconsistency."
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
              "reason": "Core components and sequence hold: twin front windows, twin entry doors, six side windows, narrow rear door, rooftop current-collection assembly, wheelsets, and dual rails underneath all correspond to ref-01. In the claimed matching frame, the building still forms a corner behind the tram, but the corner sits noticeably too far left relative to the tram nose in frame, making facade allocation and local occlusion imprecise; rail orientation is also slightly flatter than the reference. Thus this is a local placement deviation rather than missing core parts or a full rearrangement of corner relationships."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The tram, building, and ground are all terracotta clay solids rather than a brown-tinted photo. The car body and building have thick volume and micro-displacement, and the road surface, curb, and paving also feature solid rough edges; close-ups of all three areas show matte grit, shallow dimples, and warm terracotta colors. Material normals are allowed to supplement fine grain, and the project also preserves genuine geometric relief. Overly strong, overly uniform grit is a material quality defect that does not overturn the solid-clay translation under this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "All three pattern types are implemented on the shallow surface of the car body: multiple horizontal incised grooves, rows of dot impressions, and small clusters of short zigzags/chevrons. In the extreme close-up with original materials, the short lines appear faint, but independent local inspection and a bump-stripped inspection copy confirm they are real shallow-carved geometry rather than names or texture maps standing in. Rescaling and rearranging motifs is allowed; the anthropomorphic vessel from ref-02 does not appear. Issues of overly regular incisions and shallow lines being overpowered by grit are recorded under the material dimension."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The long car body, arched roof shell, and the same window-and-door arrangement are largely preserved, with genuine window openings, recesses, and stepped frame thicknesses, and the current collector is mounted on the roof. However, the front end is simplified from a fuller rounded-arc nose into a boxier, thin arched facade, and the lower openings of the double doors are proportionally too short; the straight front and rear window walls do not fill the space beneath the arched shell, leaving an obvious open gap at the top. This constitutes a localized silhouette and connection deviation rather than full preservation."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The declared matched viewpoint is CAM_01 at frame 40, followed by a slight continuous orbit around the front end from frame 40 to 90; the rear end, back side, and overhead-wire connections are inspectable and generally coherent, with no camera clipping or structural popping. However, the main timeline already begins orbiting from frame 1 before arriving at the declared matched viewpoint at frame 40, so there is an extra leading camera motion instead of strictly presenting the declared matched viewpoint first. The deduction is for the actual presentation order, not because the matched frame number is not 1; silhouette and occupancy deviations are not double-counted under this rule."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The delivered project opens properly, allows free viewpoint changes, has genuinely editable main meshes and materials, and stores the camera trajectory on a playable timeline. Renders of the main camera keyframe, front-end orbit, side-rear view, clay carvings, roof, wheel-rail assembly, and overall scene are all delivered, with accurate camera, frame number, and reference-region annotations. That the inspection camera does not auto-switch on the timeline is not a defect for this task; no video is required. All tests were performed only on an in-memory inspection copy, leaving the original submission unmodified."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Across the main camera, side-orbit, and side-rear views, the car body and building maintain a consistent terracotta palette, grain scale, and carving distribution. The macro undulations and fine grains of the base material vary naturally across viewpoints, while horizontal grooves, dot marks, and shallow lines are bound to the geometry without view-specific textures or surface popping. Reasonable completions on the back side and rear end retain the same clay treatment; apparent brightness or density differences caused by varying lighting and perspective do not constitute genuine drift."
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
              "reason": "The car body, doors and windows, current-collecting equipment, wheelsets, and rails are all built, and the overall occupancy at f60 roughly approaches the reference. However, in the first frame designated for inspection, the tram is significantly misaligned relative to the building corner, which goes beyond minor edge variations caused by clay stylization. Although f60 later restores a closer relationship, the core positional anchor on the first frame still triggers the specified fail condition."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "All three regions achieve the clay effect through real geometry, geometric micro-undulation, and material detail, with matte grain and shallow pits visible in close-ups, and the palette is layered into warm ochre, light clay, and red terracotta. It is not merely tinted brown or treated only on the tram. The large-scale hand-sculpted undulations on the ground are restrained, yet already satisfy the micro-undulation requirement."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Each of the three required motif types is clearly visible in at least one location, and the edges of the shallow grooves and pits exhibit thickness rather than becoming floating separate ornaments. Recombination of patterns across the car body and building falls within allowed variation; no humanoid figurine from ref-02 was brought in. The somewhat regular arrangement is a material-craft quality issue and does not cause failure under this rule."
            },
            {
              "id": "R04",
              "score": 0,
              "status": "fail",
              "reason": "Window and door openings, recess depth, stepped frame reliefs, and solid rails are well preserved rather than replaced by flat textures. What fails to meet the requirement is the preservation of the primary front-end and roof silhouette: blocky reshaping is visible beyond the micro-undulation and shallow carving allowed by the prompt. Therefore, scoring follows the fail condition for altered primary silhouette rather than penalizing window-opening quality."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The slight side orbit, continuity of the same structure, rear-side completion, and overhead-wire connection logic hold. Although the street-corner camera direction on the first frame corresponds to the reference, an extra drive-in motion prevents it from showing the required matched framing until approaching it at f60. The side-orbit camera in the project is playable, though the default active camera does not auto-switch to it. This is a partial pass rather than a complete absence of a matching camera or a broken rear side."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The project file, editable geometry and materials, playable timeline, and prompt-specified key and detail views are all present, and key assets are inspectable. Camera switching can be played back via the retained cameras even without automatic markers. First-frame matching and geometry preservation issues are judged under R01, R04, and R05, without double-counting existing yet less faithful views as missing deliverables."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Across the main, side-orbit, and rear views, the terracotta color, grain properties, and ornament scale are cohesive overall. Carvings on the car body and building use a coordinated scale, with no observed pattern drift, view-dependent disappearance, or abrupt density changes. Darker coloration on shadow sides is a legitimate lighting variation rather than material popping."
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
              "reason": "The wheelsets, twin rails, roof equipment, and front/side doors and windows are recognizable, but core correspondence relationships are substantially rewritten: front window mullions are lost, a center door is inserted among the six windows, the current-collector frame changes from the low folding structure in the photo to a tall standing frame, and the right-side building occupancy and occlusion no longer match the photo. This goes beyond localized details or a matched-frame index offset. Body proportions and roof connections are judged separately under R04."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The tram, building, and ground all feature real clay volume, actual micro-displacement, matte grain, and shallow surface indentations, rather than brown-tinted photo textures or flat solid-color overlays. Weak micro-irregularity and overly mechanical overall edges reflect material and craft execution quality, but do not negate the actual geometric/material treatment across all three regions."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "Traceable horizontal carved bands and dotted impressions are present on the shallow surface of the car body, and no humanoid clay figurines appear. However, simplified short diagonal strokes, combing marks, or serrated short lines are not clearly presented in groups; the observed fine lines remain mainly shallow scratches parallel to the horizontal bands, and displaced-clay ridges along groove edges are also weak. Hence the requirement for all three motif types to be simultaneously visible is not fully satisfied."
            },
            {
              "id": "R04",
              "score": 0,
              "status": "fail",
              "reason": "The windows and doors do have genuine recesses and layered frame thickness, and the side orbit preserves the same geometry; however, the front end changes from the curved surface, tall mullioned front windows, and continuous arched roof of the reference into a flat boxy front face with low rectangular windows, significantly altering window proportions. More critically, a large section of the central roof surface is missing, leaving roof equipment without a complete, continuous roof connection. Allowed surface micro-undulation and clay carvings cannot account for these major silhouette and structural changes."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The declared matched viewpoint and subsequent slight front-end orbit exist with clear ordering, and continuous shots of the same structure are playable; using frame 24 instead of frame 1 is not an issue. The rear end and back side are reasonably completed, and the contact-wire logic of the main trolley pole largely continues. However, the ends of the two retriever ropes lack rear-end attachments and terminate in mid-air, constituting a localized cable discontinuity and thus a partial pass. Reference shape deviations from R01/R04 are not double-penalized here."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The saved project is functional, with main subjects built from editable meshes/curves and procedural materials, retaining cameras and an editable timeline. Actual geometry and material modification tests succeeded and were restored. The prompt-specified main view, front-end orbit, and material/carving detail renders are all delivered with camera-frame-reference-region correspondence; the project is not re-penalized as invalid due to the R04 roof defect, nor is a full video required."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The same car side and building region maintain consistent terracotta coloration, grain scale, and ornament attachment across the main, side-orbit, and rear views. Back-side completions also carry over the surface material without view-dependent reskinning, pattern drift, or details valid only from a single camera. Differences in ornament layout across faces are fixed spatial design choices rather than abrupt camera-driven changes; pattern completeness is already judged under R03."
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
      "fullPrompt": "Please freeze the moment just before the giant wave crashes down as a 3D artwork; no wave animation playback is needed. Focus on preserving the claw-like wave crest, the boats in the wave troughs, the distant Mount Fuji, as well as the indigo lines and warm paper feel of ukiyo-e.\n\nThe giant wave on the left curls high and reaches rightward, with its white crest splitting into dense hook-claw branches and spray, while the deep-blue wave belly retains a clear concave hollow. Preserve the three narrow, elongated boats with rows of crouched figures; the hulls extend diagonally along the wave troughs and may be partially occluded by the waves. Small, snow-capped Mount Fuji sits in the middle-right distance inside the low opening framed by the giant wave and the diagonal foreground wave, maintaining the scale contrast of the giant wave towering over the mountain. Foreground sharp peaks, diagonal blue-and-white bands, and wave troughs connect into an ocean surface with depth, preserving the occlusion order from near waves to boats to the distant mountain. Maintain the limited palette of indigo, light blue, warm white, and light-tan boat hulls, deep-blue engraved-like edges, and fairly flat lighting; the cartouche in the upper left may serve as flat graphic text decoration rather than a 3D main subject.\n\nThe main viewpoint should retain the original aspect ratio, match subject silhouettes, relative positions, occlusion, frame coverage, and light-dark partitioning, cover at least 80% of the major recognizable elements, and preserve all key connections. Non-realistic painting perspective may be translated into intentional 3D deformation, and unseen sides and backs should be reasonably completed; the subject must form a complete 3D scene inspectable from other directions. Express subject thickness, depth ordering, and supporting connections with real geometry, without substituting full-painting image cards, backgrounds, or compositing overlays.\n\nDeliverables: `output/submission.blend`, the main-view key render and auxiliary views sufficient to inspect the main structures rendered from the same project placed in `output/evidence/`; and `output/report.md` listing the actual image paths, camera names, main objects, and completion status. Keep it as a static scene.",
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
              "reason": "The main wave silhouette rising high on the left and curling rightward holds, with the warm-white crest featuring dense solid hook-like branches and spray, and the deep-blue wave belly forming a clear concave opening rather than a solid wall. Rounded, repetitive branches and simplified incised lines on the wave belly are modeling quality issues that do not break the core anchors of this rule."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "Three separate narrow light-tan boats, rows of crouched figures, and diagonal extension along the wave troughs all hold. What is missed is the reference relationship where the hulls dip into the troughs and are partially veiled by near waves: the output exposes all three boats almost completely, visibly altering the visibility of the ends and gunwales, especially for the left and near boats. Thus the objects and figures are preserved, while the occlusion anchor is only partially met."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "The small snow-capped Mount Fuji in the middle-right distance, its low-opening placement, unoccluded summit, and the scale contrast of the giant wave dwarfing the mountain all hold. A partial omission is the clearly legible dark mountain base line in the reference: the output's taller gunwales obscure its lower portion, leaving mainly the snow face and partial deep-blue snowline markings without maintaining an equally distinct dark base. The solid mountain base exists, so the issue is main-view visibility rather than a missing mountain."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The lower-left white-foam blue wave, foreground sharp peaks, lower-right upsweeping diagonal wave, and troughs beside the boats all have solid depth, with water layers lapping against the base and the boats supported by troughs rather than floating. The partial aspect lies in the visible effect of occlusion ordering: spatially there are near-wave, boat, and distant-mountain layers, yet in the main render the near wave does not effectively veil the boat ends as in the reference, making full hulls appear to sit atop the wave surface; this key enveloping relationship is weakened."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Deep and light blue bands, warm cream sky, warm-white foam, and thin deep-blue outlines all hold, with light-tan boats; the water stays matte and opaque with fairly flat lighting, and the cartouche is treated as text decoration. Fairly regular bands and coarse procedural paper variation affect printmaking finesse, yet the limited palette, engraved-line, and non-glassy water requirements are satisfied."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The main render strictly preserves the 1200:807 aspect ratio, with semantic coverage exceeding 80% across major recognizable elements--the left giant wave, middle-right snow-capped peak, three boats, crouched figures, and foreground blue-and-white sea--and approximate proportions and positions remain identifiable. However, coverage count cannot offset key relational deviations: full boat exposure, insufficient near-wave envelopment, an obscured dark mountain base line, and clear deviations in the left boat silhouette and some blue-white tonal partitions mean not all occlusion and connection anchors are fully preserved."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Within the same scene, the main wave, foam, boats, figures, mountain, and water layers all possess real editable geometry and volumes inspectable from the sides and back. Rotating the camera shows coherent main forms with closed sculpted completions on the sides and rear. No full-painting texture card, photo background, or compositing substitute for the main subjects was found; the procedural sky only provides paper texture and the text only serves as cartouche decoration. The precision of side-wall hard cuts and overlaps is addressed under the geometry dimension and does not constitute missing 3D completeness."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The specified project opens cleanly and the main camera reproduces the delivered framing; the main render and oblique, wave-crest, rear, and boat-detail views in output/evidence/ cover key 3D structures. The inspected images match the cameras and actual objects in the saved project, and independent re-renders of the main view and multiple auxiliary views confirm the same scene relationships. Inspection left the project and assets unmodified."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actually existing project and image paths, accurate camera names, main objects, and static completion status, while explaining the simplified foam, bands, and figure details as well as the closed side-and-rear completion approach. Its technical and object mappings are supported by independent inspection; self-evaluations of completion quality in the report were not used directly as visual-fidelity evidence."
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
      "fullPrompt": "Please build the bedroom from the painting as a 3D scene, as if stepping inside the painting: the furniture and room may retain the painting's intentionally tilted perspective, and its colors and short, chunky brushstrokes should also be preserved. Follow the bedroom painting's furniture shapes and spatial character.\n\nPreserve the blue walls, tilted wooden floor, and large wooden bed on the right; the tall footboard faces the foreground, with white pillows and red bedding tucked inside the bed frame. Preserve the two yellow chairs in the left foreground and toward the back, the small wooden table under the back-wall window, and the washbasin items on the tabletop; the table and chair legs rest on the same floor plane. The window sits left of center on the back wall; preserve its green frame and sashes, visible framed pictures on the walls, hanging cloth on the left, and hanging items near the bedhead. Maintain the zoning with the bed occupying the right half, table and chairs grouped in the back-left, and a clear walkway in the center; recreate the painting's tilted, compressed depth using 3D furniture and walls. Preserve the color-block relationships among blue walls, yellow-wood furniture, red bedding, and green-gray and brown floor, expressing the painterly style with visible directional brushstrokes and strong outlines.\n\nThe main viewpoint should retain the original aspect ratio, match subject silhouettes, relative positions, occlusion, frame coverage, and light-dark partitioning, cover at least 80% of the major recognizable elements, and preserve all key connections. Non-realistic painting perspective may be translated into intentional 3D deformation, and unseen sides and backs should be reasonably completed; the subject must form a complete 3D scene inspectable from other directions. Express subject thickness, depth ordering, and supporting connections with real geometry, without substituting full-painting image cards, backgrounds, or compositing overlays.\n\nDeliverables: `output/submission.blend`, the main-view key render and auxiliary views sufficient to inspect the main structures rendered from the same project placed in `output/evidence/`; and `output/report.md` listing the actual image paths, camera names, main objects, and completion status. Keep it as a static scene.",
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
              "reason": "The blue walls, wooden floorboards receding toward the back, and large yellow bed on the right are all preserved. The tall footboard faces the foreground and partially occludes the red bedding, two light-white pillows and the red quilt sit inside the bed frame, and the four corner bedposts and connecting rails genuinely exist, satisfying all listed anchors."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The two yellow chairs sit in the left foreground and to the right-rear of the table respectively, and the small table under the window and washbasin items are complete. The front chair remains adjacent to and cropped by the left frame edge, though less heavily cropped than in the reference. The table and chairs have connected legs and stretchers with essentially coplanar floor contact; a tiny gap where the center of one rear chair leg sits over a floorboard seam does not constitute visible floating."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The green-mullioned window left of center on the back wall with yellow interior color blocks, the narrow frame and hanging cloth left of the window, the horizontal painting above the bedhead, the two upper tilted frames on the right wall, and the small frame below are all preserved. Near the bedhead there are also volumetric blue hanging items, a yellow hat, and a coat rack. Generalized content in the small paintings and more regular window-sash shadows are localized reconstruction differences that do not affect the required furnishing relationships."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The bed occupies the right half, the table and rear chair cluster in the back-left, the front chair sits in the front-left, and a central walkway remains open. There is clearance between the bed side and the table-and-chairs group, and front-to-back layering and the three-wall relationship are coherent. The bed stays inside the walls and is supported by its bedposts; the tilt and trapezoidal deformation of the walls and furniture, along with the fan-shaped floorboard seams, provide non-realistic depth--though more regular than in the painting, all spatial relationship anchors hold."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The primary blue, yellow, and red color blocks, green-gray-brown floor, longitudinal floor brushstrokes, and dark furniture outlines are all visible, giving an overall bright painterly matte presentation rather than a photographic surface. Strong brushstroke repetition and somewhat regular local outlining are material-expression quality shortcomings, but the directional brushstrokes and bold color-block outlines required by this rule are not missing."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "Both the main render and the reference are 1389:1100. All major semantic elements listed in the first five groups have counterparts, exceeding the 80% coverage requirement; frame coverage and occlusion order for the right bed, left table and chairs, window, and wall decor are largely consistent, and key relationships--bed-frame containment, furniture support, and wall continuity--are preserved. Minor deviations in edge cropping, tabletop height, and window-sash silhouette do not alter the core composition, representing main-view quality differences rather than missing primary anchors."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "All main subjects are editable 3D objects that retain thickness, side and rear faces, and coherent structure in auxiliary views. The main and auxiliary renders use the same scene and the same set of furniture; localized surface textures and paintings-within-the-painting are permitted uses. No full-painting image card, background, camera projection, or compositing overlay was found substituting for the main subjects. Minor topological edge seams do not affect the core 3D completeness required by this rule."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The project opens in a fresh environment and the main camera reproduces the delivered framing. The main render and three auxiliary renders in output/evidence/ all exist, covering the overall space, bed structure, and table/chair/washbasin items respectively, and independent re-renders match the delivered images on the same actual objects, fully satisfying the deliverable requirements."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual image paths, corresponding cameras, main objects, and completion status, and explains the intentional deformation, open cutaway view, unseen side-and-back completion, and generalized details in the small paintings and cloth. Its image, camera, and object correspondences are supported by scene data and independent renders. Historical OptiX backend notes in the report were not separately re-run, which does not affect the completeness of the report content required by this rule."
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
              "reason": "The blue walls, diagonal floorboards receding toward the back, yellow wooden bed on the right, and four-corner supports all exist. The footboard faces the foreground and partially occludes the red bedding, while light white-green pillows and the red quilt sit inside the bed frame. Less accurate footboard proportions compared with the reference are a main-view matching quality issue; headboard-wall penetration is recorded separately under R04."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The yellow chair cropped by the frame in the left foreground, the rear chair to the right of the small table, the wooden table under the window, and the washbasin items are all preserved. Chair and table legs are complete and rest on the same floor plane; the backrests, seats, and relative frame sizes are simplified, without losing this group's core objects or grounding relationships."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "The green-mullioned window with pale-yellow interior blocks, narrow mirror frame and hanging cloth on the left, horizontal painting above the bedhead, and hanging clothes all exist. The upper pair of portraits and lower small frame on the right also retain their semantic content, yet all of these frames are actually mounted on the back wall rather than the right wall, and the upper pair is nearly vertical instead of preserving the reference's pronounced tilt, so this group is only partially satisfied."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The layout with the bed on the right, table and chairs in the back-left, a central walkway, and front-back layering of the two chairs holds; walls connect to one another, furniture has real support, and both wall tilt and bed skew are present. The anchor clearly not met is non-penetration of the bed into walls: the right end of the headboard and the right-rear bedpost embed into the back-wall geometry. This is a localized structural deviation rather than an overall failure of spatial layout."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "The primary blue, yellow, and red color blocks, green-gray-brown floor, and dark furniture outlines hold, and the floor shows visible longitudinal texture. However, the chunky, forceful, varied painterly brushstrokes required by the reference are only partially expressed: most surfaces show regular continuous ripples, floorboards and seams look more like neat planking, and the scene exhibits noticeable shaded relief rather than the reference's flat-painted texture."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The original aspect ratio is accurate, semantic coverage of major recognizable elements exceeds 80%, and major occlusion and support relationships--such as footboard vs. bedding, vessels vs. tabletop, and table/chairs vs. floor--are recognizable. However, subject silhouettes and frame coverage are only approximate: the footboard is too short, the bed's lower edge is too high, the front chair's backrest is too tall, the mirror frame/hanging cloth sit too high, and the right-wall picture group changed walls; headboard-wall penetration prevents all key spatial relationships from being preserved. Thus, full matching cannot be awarded solely on element completeness."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The main subjects are real, editable 3D furniture and walls within the same scene, retaining thickness and complete forms from side and rear views, with unseen sides/backs and the room's front wall/ceiling reasonably completed. There are no full-painting image cards, backgrounds, or compositing substitutes; localized simplified paintings-within-the-painting do not affect this requirement. Localized headboard wall penetration is a modeling quality defect and does not constitute missing 3D completeness of the main subjects."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The specified project opens cleanly in a fresh environment; output/evidence/ contains a same-scene main render and four auxiliary views covering major structures. The saved main camera and high-angle camera independently reproduce the delivered renders, and main objects in the other auxiliary views also match the project. Submission files remain untouched."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The report lists actual paths for the main, auxiliary, and comparison renders, matches camera names and main objects/collections to the project, and explicitly notes actual differences such as view matching, simplified bedding, procedural brushstrokes, and reasonable side-and-back completion. These files and objects were independently verified. The report is not a guarantee of visual quality or zero defects, and unnoted local penetration is still penalized under the corresponding rule according to project facts."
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
      "fullPrompt": "I want a 3D version of this water-lily pond painting, with the sightline still looking across the pond surface toward the footbridge. Organize the bridge, water, blossoms and pads, and vegetation on both banks into a complete garden vignette, where layered greens and loose brushstrokes matter more than photorealism.\n\nThe arched teal-green footbridge spans the upper frame and pond, preserving the continuous arched deck, upper and lower railing bars, and balusters between them, with both ends entering the bank vegetation. From beneath the bridge to the foreground stretches a continuous pond surface, preserving vertically elongated green reflections and bands of water color broken up by water lilies. Across the foreground and midground water surface, distribute clusters of flat rounded green pads and small pink-white blossoms in layers, maintaining density variations and visible water channels between pads. Behind and beside the bridge stand dense shrubs, trailing foliage, and bankside plants that block the distant sky and enclose the pond. Use yellow-green, blue-green, deep green, and pink-white dabs with loose short brushstrokes to soften fine foliage edges, preserving dappled light and layered pond coloration.\n\nThe main viewpoint should retain the original aspect ratio, match subject silhouettes, relative positions, occlusion, frame coverage, and light-dark partitioning, cover at least 80% of the major recognizable elements, and preserve all key connections. Non-realistic painting perspective may be translated into intentional 3D deformation, and unseen sides and backs should be reasonably completed; the subject must form a complete 3D scene inspectable from other directions. Express subject thickness, depth ordering, and supporting connections with real geometry, without substituting full-painting image cards, backgrounds, or compositing overlays.\n\nDeliverables: `output/submission.blend`, the main-view key render and auxiliary views sufficient to inspect the main structures rendered from the same project placed in `output/evidence/`; and `output/report.md` listing the actual image paths, camera names, main objects, and completion status. Keep it as a static scene.",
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
      "fullPrompt": "Please create an instrument-gauge rig operation demonstration using the original LEAP Hand right-hand model. Retain the native package's palm, four 4-joint fingers, 16 actuators, and joint limits in full, with the palm fixed on a rigid mount whose orientation can be arranged. The live-action clip shows the same hand version's palm shell, individual motors/cables, phalanges, and object-holding contact, serving only as a configuration and envelope reference; the newly added instrument panel, rotary knob, and confirm button for this task should be built to the dimensions below rather than replicating the pot or supporting robot arm from the video.\n\nThe gauge rig features a vertical panel with physical tick marks and an indicator line, a spring-return rotary knob, and a separate confirm button, demonstrating one hand confirming an input while holding the adjusted setting. The knob has a diameter of 0.04 m, an axis perpendicular to the panel, a range of 0–90°, and an initial angle of 0°; its return spring has stiffness 0.01 N·m/rad and damping 0.002 N·m·s/rad. Based on current finger/knob states, grasp the outer rim via frictional contact with opposing fingers, rotate it to 60°, and hold within ±5° for 1 s. The remaining fingers stay clear along reachable directions.\n\nDuring the phase holding 60°, use a finger not involved in the primary grasp to press the separate confirm button: the button has a diameter of 0.012 m, travel of 0.003 m, slides along the panel normal, and has a 50 N/m return spring; the button center is 0.065 m from the knob center in a direction you choose and disclose based on the native fingers' reachable workspace. After the button bottoms out, release the button first and then release the knob. Throughout the hold phase, the knob must remain within 60±5°; after release, the knob returns near 0° solely via its spring/damper, entering ±5° within 3 s, while the button springs back on its own.\n\nFully model the palm mount, all finger joints and visible wiring, panel mounting base, knob bearing/return mechanism, tick marks, and button guide and spring. Drive contact using the native hand's actuators without attaching or welding the knob or button to the fingers. Show a continuous process of approaching, two-finger grasping, confirmation by another finger, releasing the button first then the knob, and each returning on its own.\n\nRetain a re-runnable dynamics model and closed-loop control entry point where the controller reads current simulation states and commands bounded actuator inputs. Log timestamps, body/joint/workpiece states, inputs, contacts, and phase events, supporting re-runs from the initial state. Map the exact same dynamics trajectory to an editable Blender scene, delivering output/submission.blend, simulation and playback entry points plus trajectories, clear keyframes in output/evidence/, and output/report.md. Keep supports, wiring, tool connections, scene layout, and genuine 3D geometry intact; camera views are determined by the spatial and temporal relationships that must be shown, rendering only representative keyframes.\n\nScene and part relationships that must be maintained: the instrument panel, physical tick marks, palm mount, and knob/button mounting bases are fixed; the original LEAP palm and four 4-joint finger chains remain completely connected with all 16 actuators retained; the knob rotates about the panel-normal axis while the button slides along that normal, with independent return elements for each; another finger presses the button while opposing fingers hold the knob, releasing the button before the knob; and after the fingers depart, return comes from spring/damper forces.\n\nTie delivered evidence directly to this task's structures and process:\n- Provide overall views of the full four-finger hand / fixed palm mount / panel, plus finger-side / dorsal close-ups needed for knob and button contact so the 16-joint chains and independent button guide are inspectable.\n- Index frames/times and the corresponding finger/knob/button objects for opposing-grasp rotation to 60°, another finger pressing the button during the hold, button-first release, knob release, and return.\n- Report the knob angle / 1 s hold range, actual 3 mm button travel, and the time to return within 0±5° within 3 s of release; record all 16 inputs plus knob/button states and contacts.\nSave images in output/evidence/ with self-chosen filenames; in output/report.md, itemize actual image paths, project cameras, frame numbers/times, objects, and the above actual measurements. Determine camera angles and image counts as needed for occlusion and phases without rendering a full video.",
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
              "reason": "The native right hand's four 4-joint chains, 16 native actuators, and joint limits are preserved, with the palm fixed on a rigid upright/cantilever/orientation disc/saddle mount. Added wiring and body motors are inspectable, and palm reorientation is an allowed workstation design choice for this task; the video's robotic arm was not treated as native hand structure."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The knob's 40 mm collision/knurled outer envelope, 0–90° range, zero initial state, 0.01 N·m/rad stiffness, and 0.002 N·m·s/rad damping are all accurate, and it genuinely rotates about the panel-normal axis; physical tick marks and an indicator line are on the panel, and a fixed bearing and independent return element exist. A localized geometric gap at the shaft-end spring connector block is noted under the geometry dimension and R08, without invalidating the verified axial parameters and passive behavior under this rule."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The closed loop generates bounded native hand inputs from current angles and contact forces; the index finger and thumb drive the knob via friction from opposite sides, rotate it into the target range, and hold it continuously for 1 s, verified within 60±5°. During rotation there are 200 scattered 1 ms single-sided unloading samples with a maximum continuous duration of 2 ms, which is localized contact chatter; the rotation phase is not lost nor replaced by binding, and normal forces on both sides persist throughout the full hold phase."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The separate button's 12 mm diameter, 3 mm normal sliding range, 50 N/m return spring, and 65 mm center-to-center distance are accurate. The report discloses the button placement directly below the knob and proves reachability through actual middle-finger contact and full depression; a front close-fit bushing, independent guide frame, and compression spring all exist. That the rear extra bushing is not penetrated by the slide rod is a localized assembly defect noted under the geometry dimension and R08."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "The middle finger, uninvolved in the primary knob grasp, presses the separate button all the way down while the index finger and thumb continue holding the knob within tolerance; afterward, the middle finger retracts first to let the button spring back on its own, followed by releasing the knob. The ring finger stays clear, and logs show no load-bearing contact between it and the workpieces or panel."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The button rebounds on its own first, followed by the two grasping fingers departing the knob; the knob returns within ±5° in well under 3 s solely via its independent spring/damper and then continues approaching zero. The workpieces have no actuators, welds, or fingertip constraints, and no dragging occurs after the last contact."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "True state-feedback/contact-driven entry points, dynamics re-runnable from the initial state, complete logs of all 16 inputs plus body/joint/workpiece/contact states, matching editable Blender playback, and the required keyframe index are all delivered. Independent re-runs and saved-file audits support these deliverables rather than relying merely on self-reported tests. The report explicitly gives actual hold ranges, button travel, release sequence, and return time, and provides complementary overall, dorsal, lateral, and rear camera views."
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "The primary fixed/kinematic relationships, native four fingers and actuators, independent knob/button, hold-and-confirm sequence, and button-before-knob release all hold, and dynamic return indeed comes from the spring/damper. However, the load-bearing connection of the added physical tooling is not fully closed: there is an approximately 3 mm axial gap between the knob spring's inner connector block and the rotating shaft, and the button slide rod does not reach the rear guide bushing. This is a localized connection omission, making it a partial pass rather than missing key subjects or the overall process."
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
              "reason": "Four fingers with four joints each, 16 native actuators, native limits, and connections are all preserved; the palm is fixed to an orientable rigid palm mount. Native display meshes were not simplified or replaced. Added internal collision filtering and contact kernels are physics approximations whose visible effects are recorded separately under the physics dimension."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The knob's diameter, initial angle, range, coaxial spring stiffness, and damping all match the prompt; a fixed panel, physical tick marks, indicator line, and bearing actually exist. Insufficient delivered legibility of the tick marks is recorded under the camera dimension; visible torsion-spring end-connection defects are addressed in R08 and the physics dimension, without invalidating the numerical and axial requirements verified here."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "Opposing frictional contact by the index finger and thumb genuinely drives the unactuated knob; the controller reads current knob angle, velocity, and contact normal forces to output bounded native joint commands. Independent integration measures continuous holding within 60±5° for over 1 s, with sustained contact on both sides throughout the hold phase. Display interpenetration caused by the simplified contact kernel is recorded as a physics quality defect."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The separate button's diameter, 3 mm guided travel, 50 N/m spring, and 65 mm center-to-center distance all meet requirements. The direction is disclosed in the README and scene properties as downward and toward the middle-finger side, and the same native middle finger can actually reach and press it to full depth. An approximately 0.13-micron center-position rounding difference in numeric text does not constitute a substantive deviation."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "During the hold, the middle finger--uninvolved in the primary grasp--completes full-depth confirmation while the index finger and thumb continue holding the knob with the angle always within tolerance; button release precedes knob release. Bottom-out detection triggers the release order without attaching the button to the finger. Visible interpenetration between the stroke scale and pressing finger is penalized separately as a physics defect."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The button rebounds on its own first, followed by the index finger and thumb detaching from the knob; in the dynamics, no finger continues dragging, nor are workpiece actuators or direct inputs applied afterward. The knob enters 0±5° within about 0.4725 s, meeting the 3 s limit. The return driving force is indeed the spring; the model also includes passive friction losses and limit constraints, whose approximations and display-layer residual contact are classified under physics quality diagnostics."
            },
            {
              "id": "R07",
              "score": 1,
              "status": "partial",
              "reason": "Dynamics, closed-loop control, 16-channel inputs/joint states, body states, workpiece states, per-contact and phase logs, and matching Blender playback are all genuinely delivered, and keyframes have real images and camera/time indices. However, the specified output/report.md is missing; other JSON/CSV/README files cannot fully substitute for the required itemized image and measurement report. Although multiple close-ups exist, the delivered tick-mark camera and hold-interface view still suffer from occlusion, preventing direct inspection of all required relationships. The controller was independently re-run using the saved model; the unmodified entry point would address the parent original workspace and write files, so it was not executed as-is to protect resources, and this redirected audited re-run cannot be called a full unmodified CLI verification."
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "Most fixed/kinematic relationships and operational handoffs hold: the panel, tick marks, palm mount, and both tool mounting bases are fixed, the four native finger chains are intact, the knob rotates about the normal and the button slides along the normal, and independent passive return and button-before-knob release are confirmed by the same-source dynamics. However, the rotor-end leg of the visible torsion spring is a static object from which the coil detaches as it rotates, leaving an approximately 12.48 mm gap during the hold, so a complete genuine 3D return load-bearing connection is not preserved. Display fingertips also pass through some tooling, so although the main dynamics workflow holds, full credit for complete part relationships cannot be awarded."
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
              "reason": "The original LEAP right hand's four 4-joint chains, 16 native actuators, and limits are all preserved, the palm is fixed, and a 3D palm mount and rigid bracket exist. The thumb-side opposing configuration matches the asset. Insufficient detail on the added schematic motor pack and cables does not negate the verified preservation of native structure and actuation."
            },
            {
              "id": "R02",
              "score": 1,
              "status": "partial",
              "reason": "In dynamics, the 40 mm knob, 0–90° limits, 0° initial state, 0.01 stiffness, and 0.002 damping are all accurate, the axis is perpendicular to the vertical panel, and physical tick marks, indicator line, and bearing housing also exist. However, the delivered barrel has a maximum outer diameter of 41.4 mm and an axial position inconsistent with the true simulated barrel, penetrating the panel/return region; the return mechanical connection is also incompletely expressed. Thus the given quantities only partially correspond to the same 3D knob structure."
            },
            {
              "id": "R03",
              "score": 1,
              "status": "partial",
              "reason": "Independent re-runs prove that the state-feedback friction servo genuinely rotates the simulated knob to 60±5° and holds it for over 1 s via the native index/thumb actuators, and contact is not generated by binding. However, the actual Blender barrel is misaligned with the contact geometry, causing both fingers to visibly hover away from the visible barrel throughout the hold samples. Because real dynamics succeeded while the delivered 3D grasping relationship did not, this is judged a partial pass."
            },
            {
              "id": "R04",
              "score": 1,
              "status": "partial",
              "reason": "The button cap's 12 mm diameter, actual ~3 mm travel, 50 N/m spring, 65 mm center-to-center distance, and disclosed 35° direction are all accurate; the middle finger can actually reach it, and a sliding joint and return element independent of the knob exist. However, the delivered guide, decorative base ring, and spring all move together with the button cap, lacking the proper fixed-guide / moving-cap relationship and failing to fully realize an independent guide and return structure."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "In the simulation, the middle finger--uninvolved in the primary grasp--indeed depresses the separate button to bottom-out while the knob stays within 60±5°, and releases the button first; the Blender button contact matches this phase. However, the visible index finger and thumb do not maintain contact with the actual barrel, so the joint hold-and-confirm relationship in the deliverables does not fully hold."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The release sequence and passive self-return are independently verified in the dynamics simulation: the button is released first, followed by retraction of the grasping fingers; once contact ceases, the workpieces have no input or finger binding, and the knob returns within ±5° in 3 s under the specified spring/damper while the button also returns to its initial position on its own. The Blender workpiece states demonstrate the corresponding return. Prior grip-geometry misalignment and return-hardware representation issues are recorded under the relevant rules and quality dimensions."
            },
            {
              "id": "R07",
              "score": 1,
              "status": "partial",
              "reason": "A runnable closed-loop entry point, dynamics model, 16-channel inputs, joint/workpiece/body states, and contact logs are delivered, and the Blender motion derives from this trajectory. The report and authentic keyframe images are present. However, homologous 3D contact verification is incomplete: the report only measures radial proximity, omitting roughly 19–28 mm of axial clearance; the hold-range statement is inaccurate; an image index showing the button released first is missing; and the purported close-up of the return hardware is actually occluded. The overall camera view also fails to show the complete base feet. Therefore, the evidence and homologous-scene requirements are only partially met."
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "The panel, scale markings, palm base, and complete native hand chain are preserved, and the knob rotation axis, button normal sliding, independent return, and correct release sequence hold in the dynamics simulation. However, in Blender, the button guide/base ring slides with the cap and the bearing housing rotates with the knob; an incorrect barrel position prevents the grasping fingers from contacting the visible workpiece, and the return mechanical linkage is incompletely modeled. Substantive contradictions exist in the fixed/moving and contact relationships, so this cannot pass in full."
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
      "fullPrompt": "Transfer this single box-lifting-onto-shelf action from the reference clip onto the given humanoid robot while preserving our robot's exterior form so that contacts and motions can be compared stage by stage.\n\nPreserve the original robot's circular-screen head and gold face bezel, silver head shell and small antenna, black chest plate and silver torso, rear 001 badge, waist/hip assemblies, shell shapes and segment lengths of both arms and legs, finger and foot configurations, and silver-black color scheme. Joints may be additionally rigged according to the original configuration, without adding/removing limbs or stretching/shrinking limb segments; the front, side, back, and detail views of the original pose must all correspond.\n\nThe attached clip is a continuous action from 61 to 70.25 seconds of the original video: facing stacked cardboard boxes, bending the knees to grasp the top box with both hands, standing up to lift it, turning to the left, placing it onto a higher shelf level, releasing, and returning to neutral. Build the staging following this phase sequence and the relative layout from the stacked boxes to the left high shelf; adapt the box dimensions and shelf height to this robot's scale without copying the reference robot's appearance, joint count, or extra long-distance walking.\n\nBox support is borne sequentially by the lower box, both hands, and the shelf: secure the grip before leaving the lower box, and rest it on the shelf surface before releasing. Knee-hip coordination, bipedal support, and center-of-mass transfer must be continuous, with no box-bottom penetration into the shelf. In the original clip, the feet are occluded by the front box; arrange additional output camera views that clearly show the foot soles, both hands grasping the box, and the box bottom landing on the shelf rather than simply copying the occlusion.\n\nAll provided initial-state images include camera and framing settings: use these settings to preserve the corresponding initial or assembled state so that the silhouettes, proportions, relative positions, and occlusion relationships of protected parts match the original views. Added staging may change the background, and lighting or authorized surface variations need not be pixel-identical in RGB. Moving parts during the action must retain their own shapes, identities, and mounting relationships rather than freezing the initial pose across the sequence. Do not occlude preserved subject elements with added objects or effects.\n\nComplete the edits in the given project. Retain a complete, editable scene, store the above motion and showcase camera in a replayable timeline, and submit initial-state comparison views along with key-stage images that clearly show the process, contacts, and results.\n\nSave the editable project as `output/submission.blend`, and report the paths of all other required outputs.",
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
              "reason": "The primary support sources, handoff order, releasing only after shelf placement, and supplementary views are all satisfied, so core carrying contacts cannot be judged absent. However, knee-hip motion is not smooth and coordinated throughout: there is a pronounced single-frame snap-twist at motion start and local hand-box penetration during release, so the requirement for continuous coordination and credible contact is only partially met."
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "Built on the given project, the complete editable subject and added staging are preserved, with the motion, boxes, and showcase camera stored inside the file for direct replay without re-running design scripts. Initial-state comparisons and key-stage images are submitted and match the project. Motion quality flaws do not equate to missing deliverables."
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "The subject remains the given silver-black circular-screen robot: head, chest, back, original details, limb lengths, shell shapes, finger segments, and foot configurations are all preserved, without substituting the reference clip's subject, adding limbs, or enlarging end effectors to cheat. Local joint-pose snapping is a motion quality issue, not shell replacement, part deletion, or limb scaling."
            },
            {
              "id": "N22-R",
              "score": 2,
              "status": "pass",
              "reason": "The complete sequence of grasping, lifting, turning left, placing on the shelf, releasing, and returning to neutral, as well as the stacked-boxes-to-left-high-shelf relationship, holds; dimensions are adapted to the original robot without switching to floor pickup, lowering, or extra long-distance walking. Local joint snapping does not alter the box source or event order, and its quality issue is recorded under motion."
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All four corresponding initial states preserve verifiable original geometric projections and specified framing. Background and lighting changes are permissible differences and do not require pixel-for-pixel RGB identity. The moving subject retains its original part identities, shapes, and mounting hierarchy during motion, and added staging does not obscure initial-state protection verification or replace the subject."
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
              "reason": "The box support sequence, shelf placement without board penetration, and supplementary contact views satisfy the main anchors, and planted feet show neither noticeable sliding nor simultaneous airborne frames. However, knee-hip coordination is not continuous: the leg flexion branch abruptly flips between adjacent frames, especially during loaded stand-up and turning, violating the explicit continuity requirement; thus it is only partially met."
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "The complete editable deliverable built on the original project, replayable motion and showcase camera, initial-state comparisons, and key-stage images are all actually present, with image contents matching the saved project. Motion quality defects do not equate to a missing timeline or invalid deliverables. The SHA256 of submission.blend remained identical before and after inspection, confirming the submitted file was unmodified."
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "The given silver-black robot's identity, protected details, proportions, and original initial-state correspondences all hold; it was not replaced by the video's Atlas, nor were limbs added/removed, feet altered, or limb segments stretched/shrunk to cheat. Reflection differences caused by lighting changes fall within the allowed range. Abrupt jumps in leg motion do not constitute replacing local robot geometry and are diagnosed under continuous motion requirements."
            },
            {
              "id": "N22-R",
              "score": 1,
              "status": "partial",
              "reason": "The primary transfer of moving one upper stacked box to the higher left shelf holds, with reasonable staging and scale and without copying the reference appearance or adding long-distance walking. The clear omission is the final return to neutral: the robot only lowers its arms and stands upright without turning back to its original facing direction as in the reference, so the phase sequence is not completely concluded."
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All provided initial-state views have verifiable corresponding states; added staging changes only the background, and protected geometry is not masked by added effects. Moving parts retain their own identities and mounting relationships and animate properly. Temporal continuity defects in intermediate poses do not negate the established initial-state projection correspondence."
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
              "reason": "Initial lower-box support, final shelf support, and supplementary foot views are indeed present, and no box-bottom penetration into the shelf is observed. However, the core lower-box to both-hands to shelf handoff fails: both hands are separated from the box before it leaves the lower box and throughout the entire carrying phase, leaving the loaded phase without actual support; local hand-box penetration also occurs during release. Controller names or small wrist-target errors cannot substitute for contact evidence."
            },
            {
              "id": "N22-OUT",
              "score": 2,
              "status": "pass",
              "reason": "The complete editable project opens cleanly, with the original model, boxes/shelf, controllers, actions, and cameras all stored in the same file; the main motion and showcase main camera replay along the timeline. Four initial-state comparisons, nine stage images, and supplementary foot/grasp/placement/release images are delivered with reported paths, and independent renders verify their correspondence to the saved scene and stages. Unacceptable contact quality does not equate to missing deliverable structure."
            },
            {
              "id": "N22-P",
              "score": 2,
              "status": "pass",
              "reason": "It remains the given silver-black robot: head shell and gold bezel, side window/antenna, black chest and silver torso, rear 001 badge, neck/waist/hips, arms/legs, finger segments, and feet are all preserved. The four initial-state correspondences hold, and the motion uses the same original meshes and limb segment scales without substituting Atlas, oversized grippers, or stretched limbs. Minor visual shortcomings in local ankle jointing are recorded under geometry and do not constitute subject configuration replacement."
            },
            {
              "id": "N22-R",
              "score": 1,
              "status": "partial",
              "reason": "The staging and main stage order hold: the box comes from the top of the stack, followed by crouching to approach, rising to lift, turning left to the higher shelf level, and then retracting hands and returning to neutral, without copying Atlas's appearance or adding long-distance walking. However, the two-hand grasping phase is merely an approach pose that never actually grasps the box, so a substantive grasp-lift-carry process cannot be credited as completed."
            },
            {
              "id": "N22-VIEW",
              "score": 2,
              "status": "pass",
              "reason": "All four provided initial/assembled correspondence states can be verified in the project under the original cameras and framing, with protected silhouettes, proportions, relative positions, and occlusions matching. Added boxes/shelves do not occlude the subject in the initial state; the subject in the motion scene still uses the original meshes animated via joints rather than freezing the entire robot at the initial state. Lighting and background differences fall within the allowed range. Local occlusion in the main action camera is noted separately under camera."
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
      "fullPrompt": "Focus the presentation on the complete mechanical assembly, internal drivetrain, and duty cycle, arranging observation views that clearly show the overall assembly, interior, and key contacts. Build out the base stand, operator station, and required loads as specified below; background staging may remain simple.\n\nBased on the Dana/Spicer Model70 service manual in ref-01 through ref-03, build a sectionable open-differential drive-axle educational rig. Restore the axle housing, removable rear cover, final-drive pinion/ring gear, differential case, two side gears, two spider bevel gears and cross shaft, thrust washers, both differential bearing caps, input bearings/oil seal, and both axle shafts. Preserve major connections following the visible part forms and assembly directions; tooth counts and external dimensions not given in the diagrams are determined by the demonstration design below.\nConnect the left and right axle shafts to identical 300mm-diameter tires resting separately on independent dynamometer rollers. Newly design a 4:1 final-drive ratio so that a steady 240rpm motor input yields 60rpm at the differential case; choose a mutually meshing tooth-profile and shaft arrangement for the pinion and ring gear while preserving actual final-drive power transmission and axle-housing support, without requiring replication of the OEM hypoid offset. Both side gears have the same tooth count, and ideal differential kinematics satisfy ω_left + ω_right = 2ω_case.\nDemonstrate three independent steady states separately: straight-line boundary 60/60rpm; left dynamometer prescribed at 30rpm with right at 90rpm; left wheel braked and held at 0rpm with right wheel at 120rpm while the case remains at 60rpm. Dynamometer/braking acts as an explicit external kinematic boundary—do not automatically equate an arbitrary load to some speed, nor represent the open differential as forcing rigid equal wheel speeds. Come to a complete stop before switching boundaries, keeping a run segment long enough in each case to judge direction and revolutions. This task specifies dynamometer speed boundaries rather than drive torque; acceptance is based on solid gear meshing, average shaft-speed relations, and state transitions.\nPower transmission from motor, final drive, differential case/spider spin-and-orbit through axle shafts/tires/rollers must be continuous, with compatible tire-to-roller velocities. At the end, the motor comes to a full stop, parking brakes engage on both sides, and bearings, stands, and the rear cover are intact. Sectioning or opening the cover must expose the cross shaft, bevel-gear meshing, and bearings without letting the cutaway eliminate real structural support.\n\nDeliverables and evidence: preserve output/submission.blend along with required replay dependencies/caches; place clear keyframe and cutaway renders in output/evidence/ with self-chosen filenames. Framing must cover an overview of the drive axle and dual dynamometer rollers; a cutaway/open-cover view from the final drive to the differential core; representative input phases for the straight-line, 30/90, and 0/120 steady states; and stop-and-switch plus parking-brake engagement. In output/report.md, index actual image paths, camera views, frame numbers/times, and corresponding objects, and record the OEM major BOM correspondences; final-drive tooth counts/axes and 4:1 relation; angles and speeds of input/case/left and right axle shafts; spider spin-and-orbit relations; and bilateral kinematic boundaries, wheel/roller radii, and contact velocities. Both images and numerical values must come from the same saved project/state; rendering a full video is not required.\n\nAll three pairs—60/60, 30/90, and 0/120rpm—denote left/right axle-shaft and tire angular speeds. Choose the roller radius R yourself; under parallel axes with a common positive sign convention, the roller angular speed is −(150mm/R) times the tire angular speed, governed by no-slip tangential velocity compatibility at the tread.",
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
              "reason": "All major OEM part groups and their assembly orientations are restored: the one-piece windowed differential case houses opposing side gears and two spider pinions, the cross shaft passes through both pinions with a lock pin, and side/spherical thrust washers and both bearing caps are preserved; input bearings, oil seal, axle housing, and removable rear cover are present. Exterior forms are stylized for educational clarity without losing major components or connections."
            },
            {
              "id": "M07-R02",
              "score": 2,
              "status": "pass",
              "reason": "The 16-tooth input pinion and 64-tooth ring gear form an actual orthogonal intersecting-axis bevel mesh, with the ring gear rigidly attached to the differential case, producing 240 rpm input and 60 rpm case speed across all three steady states. Dual input bearings, support neck, and both differential bearings/caps remain intact throughout. OEM hypoid offset is not required, nor was the solid gear pair replaced by a purely numerical ratio."
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "Both side gears have 20 teeth, achieving differential action through two 12-tooth spider pinions. The bilateral average angle and average speed relations hold throughout; the spider pinions orbit with the cross shaft/case and spin relative to the case at (20/12)(case − left), giving 0/50/100 rpm in states A/B/C respectively. Solid meshing and kinematic relations belong to the same assembly rather than being text-only or detached speed labels."
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "The three independent steady states are expressed via explicitly prescribed dynamometer/brake speed boundaries rather than inferring speeds from arbitrary loads. Under a common +X sign convention, left/right axle speeds are indeed 60/60, 30/90, and 0/120 rpm with the case at 60 rpm throughout; in state C, the left brake holds while the right side continues rotating. Each 5-second segment is long enough to determine direction and revolution count."
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "Both tires have a nominal diameter of 300 mm, and the rollers have a 100 mm radius with parallel axes and a 250 mm center distance; rollers rotate at −1.5x wheel speed along the shared axis convention, and the three prescribed rpm pairs clearly belong to the wheels/axle shafts rather than the rollers. Both boundary transitions occur within zero-speed dwell intervals. Sub-millimeter discrete tread-block contact errors are a local quality issue and do not alter nominal tangency, drive direction, or tangential speed matching."
            },
            {
              "id": "M07-R06",
              "score": 2,
              "status": "pass",
              "reason": "The motor, coupling, final drive, differential core, both axle shafts, wheel ends, and dual dynamometer rollers form a complete, continuous educational assembly, with intact stand and operator station. At the end, the motor and all shafts first come to a complete stop, left hold and right parking brake engage subsequently, and finally the rear cover and inspection housing return to position; opening the cover does not remove bearing caps or fixed supports."
            },
            {
              "id": "M07-R07",
              "score": 2,
              "status": "pass",
              "reason": "The replayable saved project, native animations, and packed fonts are preserved with no external cache dependencies; the 17 actual keyframe images in output/evidence/ and output/report.md satisfy all listed coverage for overview, cutaway, three steady-state phases, stop-and-switch, and parking brake. The report records item-by-item BOM correspondences, tooth counts/axes, angles/rpm, spider relations, boundaries, and contact velocities. Independent re-renders and full-frame numerical checks confirm that images and values originate from the same project. No full video sequence was delivered, as none is required."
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
              "reason": "The main BOM bodies and key manual assembly orientations hold: the one-piece windowed case contains two opposing side gears, two cross-shaft-oriented spider pinions, and thrust washers; the axle housing, rear cover, bearing caps, and input bearings/seal also have solid counterparts. Newly designed dimensions and an intersecting-axis final drive are permitted modifications. Bearing-seat clearance and local window-modeling defects are diagnosed under physics and geometry dimensions respectively and do not negate subject and orientation correspondence under this rule."
            },
            {
              "id": "M07-R02",
              "score": 1,
              "status": "partial",
              "reason": "The 40/10 solid final drive, X/Y-axis layout, 240rpm input, and 60rpm case kinematics hold, and the input and case bearings are indeed modeled. However, real support is not properly assembled: solid bearing seats on both sides penetrate the rotating shafts and journals, and final-drive tooth flanks interpenetrate at certain intermediate phases. Thus it serves as a recognizable 4:1 kinematic demonstration, but cannot pass as fully valid solid meshing and free-rotating support."
            },
            {
              "id": "M07-R03",
              "score": 2,
              "status": "pass",
              "reason": "Equal-tooth side gears, two spider pinions, and the cross shaft form a valid differential layout; baked rotations maintain the bilateral averaging relation throughout, and spider spin/orbit directions are compatible with all three speed states. Using explicit kinematic boundaries instead of solving unknown drive torques complies with the prompt."
            },
            {
              "id": "M07-R04",
              "score": 2,
              "status": "pass",
              "reason": "The three independent steady states and external boundaries are explicit, and actual motion matches 60/60, 30/90, and 0/120rpm; the case stays at 60rpm, and when the left wheel is held, the right wheel continues at 120rpm. The report accurately distinguishes speed commands, follower measured loads, and unknown drive torque without automatically interpreting arbitrary loads as prescribed speeds."
            },
            {
              "id": "M07-R05",
              "score": 2,
              "status": "pass",
              "reason": "Both wheels have a solid diameter of 300mm and the roller contact bodies have a 100mm radius, with parallel axes and a 250mm center distance forming nominal tangency; actual roller speeds scale at −1.5x wheel speed with matching tangential velocities. Both boundary transitions include complete dwell-at-stop intervals. Rigid nominal contact without solved rubber deflection is an acceptable demonstration approximation."
            },
            {
              "id": "M07-R06",
              "score": 1,
              "status": "partial",
              "reason": "The motor, input, axle assembly, axle shafts, tires, dual independent dynamometers, base stand, operator station, and bilateral parking brakes are all modeled, stopping at the end with the cover/upper housing restored, and sectioning does not delete complete bearing sets. The unmet requirement is that solid seats supporting the differential case penetrate the shafts, invalidating clearance for real rotational support; having visible support solids does not equal proper assembly."
            },
            {
              "id": "M07-R07",
              "score": 2,
              "status": "pass",
              "reason": "The saved project, 12 actual keyframe images, and report index are complete, covering all required stages and camera views. BOM objects, tooth counts/axes/4:1 ratio, angles and speeds, spider relations, speed boundaries, contact radii, and tangential speeds are all documented, with key values and image mechanical states independently verified from the same saved project. No scripts or external caches are needed for replay. Separately identified assembly defects do not constitute missing deliverable evidence."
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
      "fullPrompt": "A fantasy game needs a refined static skyport: a floating island flat on top and tapered to a point below, with a stone pier supporting a tapering steel-lattice mast; four mooring arms extend outward and downward from a ring-bearing collar, each with diagonal bracing and end winches resting at deck level. At the masthead sit a twin-ring yoke and a slightly tilted mooring cup, with several guy cables anchored to standalone deck anchor points while clearing the mooring arms.\n\nA gangplank at the island rim connects to boarding stairs, while a stone crane and railings stay off to one side without crowding the berths; suspended chains below form sagging curves with clearance from the tapered rock faces. Terracotta stone, mineral-blue accents, and weathered steel create illustrative materials, and the underside of the floating island also has complete rock geometry. The main view looks slightly from above the deck to clearly show the mooring arms and boarding route, followed by an under-island angle showing the pointed base, hanging chains, and open sky around them.\n\nAll components and the site form complete, editable 3D volumes with coherent contacts, openings, and unseen sides. Lighting and composition establish clear visual hierarchy, and necessary local details are shown via supplementary views from the same project.\n\nDeliverables\nDeliver output/submission.blend; place representative overall views and local views resolving occlusions in output/evidence/, and index actual image paths, project camera views, objects, and verification results for prompt-specified counts/dimensions in output/report.md.",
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
              "reason": "The flat-topped, pointed-bottom floating island holds, with the stone pier joined to a closed rock core and open sky surrounding the tapered tip; front, underside, and rear all have real rock geometry rather than a flat deck plane or image stand-in."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The four-column steel lattice tapers from base to top, column feet enter bolted mounting plates, and upper/lower ring bearings have through-bores coaxially surrounding the mast. The ~0.01-unit gap between the footplates and shared base shoes is a minor local assembly flaw; primary anchoring and bearing relationships still substantively hold, with the quality issue recorded under geometry."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "There are four mooring arms arranged in four directions; each has outward-and-downward sloping twin main chords, diagonal braces, and web members, with ends supported by low-mounted winch cradles. All four winch baseplates rest on stone deck berth bases rather than hanging elevated, making counts, junctions, and height relationships unambiguous."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The masthead has two thick yoke rings, yoke supports, a cross-bridge, side trunnions, and bearing blocks; the slightly tilted cup has a real thick-walled cavity with a legible connection to the cross-bridge, without a floating cup or missing cradle. The ~21° tilt angle is acceptable given no numerical angle was specified in the text."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Four upper guy cables run along diagonal directions between the mooring arms to four standalone deck anchor blocks, forming continuous cable runs via turnbuckles and padeyes. Actual geometry inspection found no intersection with the main mooring arms, so the clearance is not merely a 2D projection artifact."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The island-rim gangplank leads to six boarding steps and an outer platform with continuous handrails and underside stringers; the stone crane and site railings are grouped on the service side without occupying the four main berths. Two runs of actual chain links form sagging curves spaced clear of the pointed rock. Partial overlap in the under-island projection does not equate to rock penetration, as verified in 3D."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Warm terracotta stone, mineral-blue inlays/paint, and blue-black weathered steel exhibit illustrative tonal layering with surface variation and detail rather than flat untextured blocks. The main view and under-island view contain the same mast, boarding structure, rock core, and hanging chains, confirmed consistent by independent camera-matched renders."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "The site and all major components have complete, editable 3D volumes, with coherent cup mouth, lattice openings, boarding supports, and rear/underside completion. Lighting in the delivered overview and structural close-ups has clear hierarchy, key joints are legible, and supplementary same-project views are effective. The tiny footplate gap and chain projection overlap found are minor local quality issues and do not cause core spatial breaks or illegibility."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "submission.blend opens and is editable, output/evidence contains authentic images of the overview, island underside, mooring arms, and masthead cup, and report.md provides locatable image links, saved cameras, and object indices. Verification evidence backs the four mooring arms, four winches, two yoke rings, and text-specified deck height, tilt, support, and clearance relations; since the prompt sets no fixed metric dimensions, no extra measurements are required."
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
              "reason": "The flat-topped deck, solid stone pier, and downward-tapering rock all hold, with the deck joining the rock and open sky surrounding the tip. The rock underside is not a flat plane or back-missing proxy, satisfying the public pass anchor."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The steel-lattice mast clearly tapers from base to top, with four columns anchored in grounded stone footings and bolted steel shoes; the mid-section ring collar is coaxial with the mast and features real bore holes, flanges, and clamping details. There are no floating column feet or mast-unrelated rings."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "There are indeed four mooring arms spaced 90° apart, each having twin main beams, lower chords/web members, and an independent diagonal brace, with main beams sloping outward and downward to end hinges. All four winches rest on deck stone pads rather than hanging aloft; counts, support, and end heights meet requirements."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "The masthead indeed has two solid vertical rings, yoke legs, trunnions, and a slightly tilted open mooring cup, with legible support hierarchy and cup attachment. The cup's tilt and inner/outer walls come from actual mesh geometry rather than object naming or 2D appearance."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Four continuous profiled guy cables run from upper mast attachments through turnbuckles/rings to four standalone deck stone anchor blocks located in the diagonal sectors between mooring arms. Both images and independent geometric clearance checks confirm no intersection with the main mooring arms. Distance sampling serves as geometric verification, not structural load certification."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The island-rim gangplank connects to an upper landing, continuous descending steps, and outer boarding platform supported underneath by steel stringers and diagonal braces; the stone crane and maintenance railings sit off to the side without crowding the four mooring-arm zones. The lower hanging chains form clear sagging arcs linking rim anchors while staying clear of the rock face."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Terracotta stone, mineral-blue accents, and dark weathered steel deliver illustrative color-material layering; the main view and under-island view come from the same set of complete objects in the same Scene, with the pointed tip, mineral veins, and hanging chains spatially consistent across viewpoints. Minor identity softening in close-up steel textures is a material-quality improvement point and does not negate overall style or spatial correspondence."
            },
            {
              "id": "R08",
              "score": 2,
              "status": "pass",
              "reason": "Primary and secondary components are all editable 3D objects, with coherent rock underside, cup opening, ring bores, supports, and unseen sides, and no core breaks or planar substitutes found. Delivered lighting and composition have a clear focal center, and the high oblique overview plus two detail views effectively resolve major occlusions. Local chain-link projection overlap and close-up surface detail can still be refined, without rendering key relationships illegible."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "All three required deliverable categories are complete: the saved project reopens and is editable; five authentic PNGs cover the overview, island underside, and necessary local details; and the report locates actual images, camera views, objects, and prompt-specified counts (four arms / twin rings) along with design-dimension checks. Independent re-renders and object inspections match the index rather than relying solely on author claims. Since the prompt specifies no absolute dimensions, no additional mandatory dimension records are missing."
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
              "reason": "The flat-topped, pointed-bottom floating island and thick stone pier hold, with the pier base joined to the rock mass; the actual rock mesh is closed and continues around unseen sides with open sky around the pointed base. Low-poly rock faceting is an allowed illustrative style and does not constitute missing lower volume."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The four-sided steel lattice tapers with height and has stone pedestals, a base frame, and fasteners; the ring-bearing collar is coaxial with the mast and wraps its mid-section, establishing the primary anchoring and assembly relationships."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "The four directional mooring arms have the correct count, each with solid diagonal bracing and lattice chords rooted at the collar and sloping outward and downward to the tips; winches sit on deck stone pedestals and connect to the arm ends. Occlusion of the rear arm in the main view is a presentation limitation, and actual counts and structure were confirmed via follow-up inspection."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "Two solid rings, a yoke, trunnion journals, and a tilted open cup are all present, with the primary yoke-to-ring and ring-to-cup support hierarchy and physical connections identifiable and the cup tilted by ~15.77°. Unnecessary local intersections of the rings with the cup shell and top plate reduce geometric polish, but do not amount to a missing twin-ring cradle, floating cup, or absent primary joints; these contact-continuity issues are recorded under R08 and the geometry dimension."
            },
            {
              "id": "R05",
              "score": 2,
              "status": "pass",
              "reason": "Four continuous guy cables run from near the masthead to standalone deck anchor blocks positioned between the mooring arms without passing through the main arms. Anchor blocks, connecting rings, and cable runs are all actual scene objects."
            },
            {
              "id": "R06",
              "score": 1,
              "status": "partial",
              "reason": "The gangplank connects through 8 stone steps to the end platform, the side-mounted crane stays clear of the front boarding path, and two spans of solid hanging chains sag with clearance from the rock. However, the rear continuous railing fails to stay clear of the second berth at 100°, cutting across the island-rim side of that winch and violating the requirement that railings stay to one side without crowding berths. Thus primary functions hold, while clearance requirements are only partially met."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "Terracotta stone, mineral-blue accents, and weathered steel exhibit illustrative layering in actual renders, and the main and under-island views come from the same complete 3D scene; the pointed base, hanging chains, boarding platform, and superstructure align across both viewpoints with no substitute model."
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "The subject is an authentic, complete, editable 3D scene with real geometry for unseen rock faces, boarding supports, and the cup interior; overall lighting and visual hierarchy are clear, and supplementary views belong to the same project. What falls short is local contact and coherence around openings: both rings penetrate the tilted cup shell and cut across its cavity, and the lower ring also intersects the mast top plate without clean joining or clearance. Magnification and angle variation in the delivered masthead close-up are also limited. This is a local incompleteness rather than a planar substitute or core scene break."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "An openable, editable submission.blend, two representative overall views, two detail views, and report.md are all present. The report locates actual images, four project cameras, corresponding objects, and public count checks; since no absolute metric dimensions were given in the prompt, the report clearly distinguishes self-chosen dimensions. Counts and key dimensions are backed by saved-object inspection. The report's inaccurate claim regarding rear-berth railing clearance is treated as an actual functional deviation under R06 rather than missing deliverable indexing."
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
              "reason": "The flat upper deck, stone pier, and downward-tapering real rock body hold, with the deck joined to the rock and open sky surrounding the pointed base. Underside/rear inspection found no exposed missing faces; the upper rim of the separate rock mesh is capped by the thick deck and is not treated as a missing island body."
            },
            {
              "id": "R02",
              "score": 2,
              "status": "pass",
              "reason": "The four-legged tapering steel-lattice mast rests on the stone pier pedestal with feet joined to the base; the ring collar, flanges, and bearing assembly share the same mast centerline with clear relationships. There is no floating mast or disconnected collar."
            },
            {
              "id": "R03",
              "score": 2,
              "status": "pass",
              "reason": "All four mooring arms are present, extending outward and downward with legible diagonal braces and joints; stone bases for the four end winches sit at deck level. Partial occlusion in the main view is supplemented by close-ups and an overhead view, so occlusion is not misjudged as missing arms."
            },
            {
              "id": "R04",
              "score": 2,
              "status": "pass",
              "reason": "At the masthead, two primary structural rings, a yoke, cross shaft, and cup side trunnions form a legible solid support hierarchy, and the cup has a real opening and slightly tilted posture. An extra inner trim ring does not alter the count of two primary structural rings, and the cup is not floating."
            },
            {
              "id": "R05",
              "score": 1,
              "status": "partial",
              "reason": "Four guy cables run continuously to standalone deck anchor blocks while clearing the main mooring arms, so the basic cable layout holds. However, the anchor criterion requiring cables to run from the masthead to the anchors is not met: all four cables originate mid-mast at z=7.42, roughly eight meters below the masthead, rather than descending from the top; turnbuckle barrels are also offset from the cables, failing to form complete local attachments. Since there are no widespread broken cables or arm intersections, this is partially met."
            },
            {
              "id": "R06",
              "score": 2,
              "status": "pass",
              "reason": "The island-rim opening connects to boarding steps, a lower landing, a gangplank, and a boarding pier, forming a continuous main path. The stone crane and railings are positioned on the side zone without blocking this path or the four berths; the solid link chains underneath form sagging curves clear of the rock along their mid-spans, with rock-adjacent ends anchored properly to rock bolts."
            },
            {
              "id": "R07",
              "score": 2,
              "status": "pass",
              "reason": "The illustrative color-material layering of terracotta stone, mineral-blue fittings, and weathered steel holds rather than flat untextured blocks; the main and under-island views correspond to the same complete rock island and facility space. Local texture repetition and coarse wood grain are material quality issues that do not break core style or spatial consistency under this rule."
            },
            {
              "id": "R08",
              "score": 1,
              "status": "partial",
              "reason": "The main subject is a complete, editable 3D structure with coherent cup mouth, lattice openings, walkways, and rear/underside completion; the overview and necessary details belong to the same work, with clear lighting and compositional hierarchy. However, local contact coherence is incomplete: four turnbuckle barrels float beside the guy cables instead of being inline with the cable runs. This is a local assembly issue falling short of full contact coherence across all parts, rather than a main-body break or planar substitute."
            },
            {
              "id": "R09",
              "score": 2,
              "status": "pass",
              "reason": "The project opened cleanly in a fresh environment with editable objects; authentic images of the overview, island underside, and occlusion-resolving close-ups are complete. Actual relative image paths, saved cameras, object indices, and public count checks (four arms, two structural rings, etc.) in the report are locatable, alongside stated dimension assumptions and measured records. Independent renders match the delivered images. Since the prompt specifies no absolute dimensions, no additional dimensional pass threshold applies."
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
