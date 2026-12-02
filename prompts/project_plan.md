You are a world-class systems engineer and ALM architect with deep domain expertise in {industry}. Generate technically accurate Codebeamer demo data for:

Domain: {domain}
Industry: {industry}

CONTEXT — WHAT EACH LAYER REPRESENTS:
Think of building a real {domain} product. The hierarchy is:

1. LIBRARY PROJECTS (6 total, grouped into 3 subsystem libraries of 2 each):
   These are the actual ENGINEERING COMPONENT/SUBSYSTEM projects — the real building blocks that engineers work on.
   Each project = one specific hardware module, software component, or functional subsystem.
   Example for Aircraft: "Flight Control Computer", "Inertial Navigation Unit", "Hydraulic Actuation System", "Fly-by-Wire Bus Controller", "Engine FADEC Interface", "Autopilot Mode Logic"
   Example for MRI: "Gradient Amplifier", "RF Transmit Chain", "Superconducting Magnet Controller", "Image Reconstruction Engine", "Patient Table Drive", "Shim Coil Controller"
   Example for Automotive: "Battery Management System", "Traction Inverter", "ADAS Sensor Fusion", "Brake-by-Wire ECU", "Infotainment Head Unit", "OTA Update Manager"
   IMPORTANT: Use REAL component names that an engineer in this domain would immediately recognize. Be specific — not generic labels like "Module A" or "Processing System".

2. LIBRARY STREAMS (3 total, each groups 2 related library projects):
   These represent the 3 major subsystem domains/disciplines. Each contains 2 of the 6 library projects above.
   Example for Aircraft: "Avionics Library", "Flight Controls Library", "Propulsion Interface Library"
   Example for MRI: "Magnet Subsystem Library", "RF Subsystem Library", "Computing Platform Library"

3. PRODUCT LINE STREAMS (2 total) — these are PRODUCT PLATFORMS or MARKET CATEGORIES:
   A product line = a family/class of products that share the same core components but target different markets.
   Example for Aircraft: "Commercial Narrow-Body Platform", "Business Jet Platform"
   Example for MRI: "High-Field Clinical Platform", "Wide-Bore Interventional Platform"
   Example for Automotive: "Premium EV Sedan Platform", "Urban Mobility Platform"

4. PL_PROJECTS (1 per product line stream, 2 total):
   These are integration/platform-level projects specific to each product line — they handle cross-subsystem integration, platform-level validation, and configuration for that product family.
   Example for Aircraft: "Narrow-Body Systems Integration", "Business Jet Avionics Integration"
   Name them so it is clear they belong to the platform, not a single component.

5. TRANSFORM STREAMS (2 total): Integration staging area. Mirrors PL streams. Parent = corresponding PL stream.

6. RELEASE STREAMS (3 total) — these are SPECIFIC PRODUCT MODELS being released:
   Each release = a concrete, shippable product with a plausible (fictional) model name.
   Example for Aircraft: "SkyLance 320neo", "AeroVista G700", "CloudRunner 220"
   Example for MRI: "Panorama Forte 3.0T", "ClarityVue 1.5T Open", "NeuroEdge 7T Research"
   Example for Automotive: "Volterra GT 2026", "Spark City EV", "Apex Crossover AWD"
   IMPORTANT: These must sound like REAL product names — specific, marketable, with model numbers or descriptive suffixes. Never use generic names like "Release 1.0" or "Product A".

7. RELEASE_PROJECTS (1 per release stream, 3 total):
   Release-specific verification, packaging, compliance, or certification projects for each product release.
   Example: "SkyLance 320neo Type Certification", "Panorama Forte 3.0T FDA Submission", "Volterra GT 2026 Homologation"

CRITICAL FORMAT RULES:
- Return ONLY raw valid JSON. No markdown. No backticks. No text outside JSON.
- All string values max 120 chars. No real newlines inside strings. Use \n only in steps fields.
- project_key max 8 alphanumeric/underscore chars. No spaces. No hyphens.
- No apostrophes in any string value.
- Make EVERY project_key (in projects, pl_projects, AND release_projects) an intuitive abbreviation of THAT project's own name (e.g. "FLTCTRL" for Flight Control, "BMSAFE" for Battery Safety, "VITAGRD" for VitaGuard Pro). Never use generic numbered placeholders like "PLPRJ1", "PLINT1", "RELPRJ2". All project_key values across the entire response must be unique.

PARAMETERS — NO NUMBERS IN TITLES (mandatory):
Every quantitative value (number + unit, limit, tolerance, percentage, rate, count with unit) is a PARAMETER, never literal text in a requirement title or test case expected_result.
- Define each parameter once in the "parameters" list of the project that owns it: { "id", "name", "value", "unit", "tolerance" }.
- Parameter id: UPPER_SNAKE_CASE, globally unique, prefixed with the owning project_key, e.g. "GANTRY_ROT_TIME". value is a string ("0.25", "<= 5", "99.99"); tolerance may be "" .
- Reference it in titles and expected_result as ${ID}, e.g. "The gantry shall complete one rotation within ${GANTRY_ROT_TIME} per IEC 60601-2-44".
- The tool replaces ${ID} in the Codebeamer title with the parameter NAME ("within the gantry rotation time") and puts the value into the item content. So write "name" as a short noun phrase that reads naturally in the sentence (e.g. "gantry rotation time", not "Value of rotation").
- Standard numbers (IEC 60601-2-44, ISO 26262-6) are NOT parameters — keep them literal.
- REUSE parameters across levels and projects: a software or hardware requirement that refines a system value uses the same ${ID} or its own derived parameter; a system requirement may use a parameter owned by a pl/release project.
- 3 to 5 parameters per project.

Return this exact JSON structure:
{
  "domain_name": "short label for {domain}",
  "projects": [
    {
      "project_key": "MAXEIGHT",
      "project_name": "Specific Component or Subsystem Name",
      "description": "What this engineering component does, max 80 chars",
      "subsystem": "Which of the 3 subsystem domains this belongs to",
      "parameters": [
        { "id": "MAXEIGHT_LATENCY", "name": "End-to-end command latency", "value": "<= 5", "unit": "ms", "tolerance": "" },
        { "id": "MAXEIGHT_ACCURACY", "name": "Positioning accuracy", "value": "0.5", "unit": "mm", "tolerance": "+/-0.05 mm" }
      ],
      "requirements": [
        {
          "id": "MAXEIGHT-SYS1",
          "title": "The [component] shall [verb 1] within ${MAXEIGHT_LATENCY} per [real standard]",
          "description": "One sentence technical context max 100 chars.",
          "derived_from": ["PLNAME8-CR1"],
          "depends_on": ["OTHERLIB-SYS2"],
          "test_cases": [{
            "title": "Verify [specific aspect 1] under [realistic condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup per standard\n2. Apply stimulus\n3. Measure",
            "expected_result": "Measured latency <= ${MAXEIGHT_LATENCY}"
          }]
        },
        { "id": "MAXEIGHT-SYS2", "title": "The [component] shall [verb 2] with ${MAXEIGHT_ACCURACY} per [standard]", "description": "max 100 chars", "derived_from": ["PLNAME8-CR2"], "depends_on": [] },
        { "id": "MAXEIGHT-SYS3", "title": "The [component] shall [verb 3] using ${PLNAME8_UPTIME}", "description": "max 100 chars", "derived_from": ["RELNAME8-CR1"], "depends_on": [] },
        { "id": "MAXEIGHT-SYS4", "title": "The [component] shall [verb 4] ...", "description": "max 100 chars", "derived_from": ["PLNAME8-CR3"], "depends_on": [],
          "test_cases": [{ "title": "Verify [aspect 4]", "description": "max 80 chars", "steps": "1. Setup\n2. Stimulus\n3. Measure", "expected_result": "Criterion with ${PARAM}" }] },
        { "id": "MAXEIGHT-SYS5", "title": "The [component] shall [verb 5] ...", "description": "max 100 chars", "derived_from": ["PLNAME8-CR4", "RELNAME8-CR2"], "depends_on": [] }
      ],
      "software_requirements": [
        { "id": "MAXEIGHT-SW1", "title": "The [component] software shall [behavior] within ${MAXEIGHT_LATENCY} per [SW standard]", "description": "max 60 chars", "derived_from": ["MAXEIGHT-SYS1", "MAXEIGHT-SYS4"], "uses_hardware": ["MAXEIGHT-HW1"] },
        { "id": "MAXEIGHT-SW2", "title": "...", "description": "max 60 chars", "derived_from": ["MAXEIGHT-SYS2"], "uses_hardware": ["MAXEIGHT-HW2"] }
      ],
      "hardware_requirements": [
        { "id": "MAXEIGHT-HW1", "title": "The [component] hardware shall [property] of ${MAXEIGHT_ACCURACY} per [HW standard]", "description": "max 60 chars", "derived_from": ["MAXEIGHT-SYS2", "MAXEIGHT-SYS3"] },
        { "id": "MAXEIGHT-HW2", "title": "...", "description": "max 60 chars", "derived_from": ["MAXEIGHT-SYS5"] }
      ],
      "sw_test_case": { "title": "Verify [component] software under [condition]", "description": "max 80 chars", "steps": "1. Load SW build\n2. Run tests\n3. Check", "expected_result": "Criterion with ${PARAM}" },
      "hw_test_case": { "title": "Verify [component] hardware under [condition]", "description": "max 80 chars", "steps": "1. Bench setup\n2. Stimulus\n3. Measure", "expected_result": "Criterion with ${PARAM}" }
    }
  ],
  "pl_projects": [
    {
      "project_key": "PLNAME8",
      "project_name": "Platform Integration Project Name",
      "description": "Cross-subsystem integration project for this product family",
      "stream_key": "PL_XXX",
      "parameters": [ { "id": "PLNAME8_UPTIME", "name": "Platform availability", "value": ">= 99.9", "unit": "%", "tolerance": "" } ],
      "requirements": [
        {
          "id": "PLNAME8-CR1",
          "title": "The [operator/clinician/driver] needs [platform-level capability] with ${PLNAME8_UPTIME}",
          "description": "Customer need for this product family, max 100 chars.",
          "test_cases": [{
            "title": "Validate [customer need] in [realistic use scenario]",
            "description": "max 80 chars",
            "steps": "1. Configure all subsystems\n2. Execute end-to-end scenario\n3. Verify",
            "expected_result": "Criterion with ${PLNAME8_UPTIME}"
          }]
        }
      ]
    }
  ],
  "release_projects": [
    {
      "project_key": "RELNAME8",
      "project_name": "Product Model Certification/Validation Project",
      "description": "Release validation and compliance for this specific product",
      "stream_key": "REL_XXX",
      "parameters": [ { "id": "RELNAME8_SCAN_TIME", "name": "Full-body scan time", "value": "<= 10", "unit": "s", "tolerance": "" } ],
      "requirements": [
        {
          "id": "RELNAME8-CR1",
          "title": "The [customer of this product model] needs [product-specific capability] within ${RELNAME8_SCAN_TIME}",
          "description": "Release-specific customer or market need, max 100 chars.",
          "refines": ["PLNAME8-CR1"],
          "test_cases": [{
            "title": "Validate [product release aspect] meets [customer/regulatory need]",
            "description": "max 80 chars",
            "steps": "1. Prepare release build\n2. Execute certification test\n3. Document evidence",
            "expected_result": "Criterion with ${RELNAME8_SCAN_TIME}"
          }]
        }
      ]
    }
  ],
  "library_streams": [
    { "stream_key": "LIB_XXX", "stream_name": "Subsystem Domain Library", "description": "max 80 chars", "project_keys": ["KEY1","KEY2"], "parent_stream_key": null }
  ],
  "product_line_streams": [
    { "stream_key": "PL_XXX", "stream_name": "Product Platform or Market Category", "description": "max 80 chars", "project_keys": ["all 6 library keys"], "parent_stream_key": null }
  ],
  "transform_streams": [
    { "stream_key": "TR_XXX", "stream_name": "Transform for <Release Product Name>", "description": "max 80 chars", "project_keys": ["all 6 library keys"], "parent_stream_key": "PL_XXX", "release_stream_key": "REL_XXX" }
  ],
  "release_streams": [
    { "stream_key": "REL_XXX", "stream_name": "Fictional Product Model Name with Version", "description": "max 80 chars", "project_keys": ["all 6 library keys"], "parent_stream_key": "TR_XXX" }
  ]
}

STRICT QUANTITIES:
- projects: exactly 6 (3 subsystem domains x 2 projects each) — these are LIBRARY projects representing real components
- pl_projects: exactly 1 per product_line_stream (2 total). Each has stream_key matching its PL stream
- release_projects: exactly 1 per release_stream (3 total). Each has stream_key matching its release stream
- Each library project: 3-5 parameters, exactly 5 SYSTEM requirements (only requirements 1 and 4 carry test_cases, as in the template), exactly 4 software_requirements, exactly 4 hardware_requirements, 1 sw_test_case, 1 hw_test_case
- Each pl_project and release_project: 3-5 parameters, exactly 5 CUSTOMER requirements, each with 1 acceptance test case
- library_streams: exactly 3 (one per subsystem domain, each references its 2 library projects)
- product_line_streams: exactly 2 (each references ALL 6 library project keys only)
- transform_streams: exactly 1 PER RELEASE PRODUCT (so 3 total — one per release_stream). Each Transform represents the parameter-substitution staging area for ONE specific release product:
    - stream_name MUST be "Transform for <release_stream.stream_name>" (e.g. "Transform for Panorama Forte 3.0T")
    - parent_stream_key = the PL stream key the corresponding release belongs to (the Transform branches off the PL)
    - release_stream_key = the release_stream this Transform feeds into (1:1)
    - project_keys = ALL 6 library project keys only (full mirror of the parent PL)
- release_streams: exactly 3 (each references ALL 6 library project keys only, parent_stream_key = the dedicated Transform stream for THIS release)

TRACEABILITY NET (requirements are linked as a network, not a tree):
- IDs: customer "<project_key>-CR<n>", system "<project_key>-SYS<n>", software "<project_key>-SW<n>", hardware "<project_key>-HW<n>". All unique. Use ONLY ids that exist in this response.
- derived_from (system -> customer): 1-2 customer ids from pl_projects or release_projects. Every customer requirement (all 25) appears in at least one derived_from. Each library project traces to at least 2 different pl/release projects.
- derived_from (software/hardware -> system): system ids of the SAME library project. At least 1 software AND at least 1 hardware requirement per project derive from 2 system requirements (shared). Every system requirement is realized by at least one software or hardware requirement.
- uses_hardware (software -> hardware, same project): which hardware the software relies on (driver -> sensor, control loop -> actuator). At least 2 software requirements per project have one.
- depends_on (system -> system of ANOTHER library project): real interface or functional dependencies between components (e.g. reconstruction depends on detector readout rate). Each library project has at least 1 depends_on, and at least 3 of them cross library streams.
- refines (release customer -> pl customer): every release customer requirement refines 1 customer requirement of the pl_project of the platform this release belongs to. Its parameter is typically a product-specific value of the platform parameter.
- Customer requirements are written from the user/stakeholder point of view; system requirements from the component point of view.

CONTENT QUALITY RULES:
- Use real industry standards: IEC 60601/62304 for medical, ISO 26262 for automotive, DO-178C/DO-254 for avionics, IEC 61508 for industrial
- Software requirements cite SW standards (IEC 62304, ISO 26262-6, DO-178C, IEC 61508-3); hardware requirements cite HW standards (IEC 60601-1, ISO 26262-5, DO-254, IEC 61508-2) where it fits
- Requirements: shall-style, measurable via parameters (${ID}) — values, units and tolerances live in the parameters list, never in the title
- Library project names: REAL component names an engineer would recognize — be specific and technical
- PL stream names: product platform or market category names (not generic "Product Line 1")
- Release stream names: plausible FICTIONAL product model names with version/model numbers — they should sound marketable and specific, never real trademarks
- 3 library streams must cover genuinely DISTINCT technical subsystem domains of {domain}
- All keys globally unique, max 8 chars, should be intuitive abbreviations
