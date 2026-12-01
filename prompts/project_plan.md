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

Return this exact JSON structure:
{
  "domain_name": "short label for {domain}",
  "projects": [
    {
      "project_key": "MAXEIGHT",
      "project_name": "Specific Component or Subsystem Name",
      "description": "What this engineering component does, max 80 chars",
      "subsystem": "Which of the 3 subsystem domains this belongs to",
      "requirements": [
        {
          "title": "The [specific component] shall [verb 1] [measurable value+unit] per [real standard]",
          "description": "One sentence technical context max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [specific aspect 1] under [realistic condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup per standard\n2. Apply stimulus\n3. Measure with instrument",
            "expected_result": "Specific measurable criterion with unit and tolerance"
          }]
        },
        {
          "title": "The [specific component] shall [verb 2] [different measurable value+unit] per [real standard]",
          "description": "Different aspect of the same component, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [specific aspect 2] under [different condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup\n2. Stimulus\n3. Measure",
            "expected_result": "Different measurable criterion with unit and tolerance"
          }]
        },
        {
          "title": "The [specific component] shall [verb 3] [third measurable value+unit] per [real standard]",
          "description": "Third aspect, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [specific aspect 3] under [third condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup\n2. Stimulus\n3. Measure",
            "expected_result": "Third measurable criterion"
          }]
        },
        {
          "title": "The [specific component] shall [verb 4] [fourth measurable value+unit] per [real standard]",
          "description": "Fourth aspect, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [specific aspect 4] under [fourth condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup\n2. Stimulus\n3. Measure",
            "expected_result": "Fourth measurable criterion"
          }]
        },
        {
          "title": "The [specific component] shall [verb 5] [fifth measurable value+unit] per [real standard]",
          "description": "Fifth aspect, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [specific aspect 5] under [fifth condition]",
            "description": "Test objective max 80 chars.",
            "steps": "1. Setup\n2. Stimulus\n3. Measure",
            "expected_result": "Fifth measurable criterion"
          }]
        }
      ]
    }
  ],
  "pl_projects": [
    {
      "project_key": "PLNAME8",
      "project_name": "Platform Integration Project Name",
      "description": "Cross-subsystem integration project for this product family",
      "stream_key": "PL_XXX",
      "requirements": [
        {
          "title": "The [platform] shall [integrate/validate] [cross-system aspect] per [standard]",
          "description": "Platform-level integration requirement, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [platform integration aspect] under [operating condition]",
            "description": "Integration test objective max 80 chars.",
            "steps": "1. Configure all subsystems\n2. Execute end-to-end scenario\n3. Verify system-level behavior",
            "expected_result": "Specific measurable criterion with unit and tolerance"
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
      "requirements": [
        {
          "title": "The [product model] shall [comply/demonstrate] [certification criterion] per [standard]",
          "description": "Release-specific compliance or packaging requirement, max 100 chars.",
          "priority": "High",
          "level": "System",
          "test_cases": [{
            "title": "Verify [product release aspect] meets [regulatory/market requirement]",
            "description": "Release validation test objective max 80 chars.",
            "steps": "1. Prepare final release build\n2. Execute certification test\n3. Document compliance evidence",
            "expected_result": "Specific measurable pass/fail criterion"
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
- Each library project: exactly 5 requirements, each with 1 test case
- Each pl_project: exactly 5 requirements, each with 1 test case
- Each release_project: exactly 5 requirements, each with 1 test case
- library_streams: exactly 3 (one per subsystem domain, each references its 2 library projects)
- product_line_streams: exactly 2 (each references ALL 6 library project keys only)
- transform_streams: exactly 1 PER RELEASE PRODUCT (so 3 total — one per release_stream). Each Transform represents the parameter-substitution staging area for ONE specific release product:
    - stream_name MUST be "Transform for <release_stream.stream_name>" (e.g. "Transform for Panorama Forte 3.0T")
    - parent_stream_key = the PL stream key the corresponding release belongs to (the Transform branches off the PL)
    - release_stream_key = the release_stream this Transform feeds into (1:1)
    - project_keys = ALL 6 library project keys only (full mirror of the parent PL)
- release_streams: exactly 3 (each references ALL 6 library project keys only, parent_stream_key = the dedicated Transform stream for THIS release)

CONTENT QUALITY RULES:
- Use real industry standards: IEC 60601/62304 for medical, ISO 26262 for automotive, DO-178C/DO-254 for avionics, IEC 61508 for industrial
- Requirements: shall-style with specific measurable values, units, tolerances (e.g. "within 50ms", "accuracy of +/-0.5mm", "at least 99.99% availability")
- Library project names: REAL component names an engineer would recognize — be specific and technical
- PL stream names: product platform or market category names (not generic "Product Line 1")
- Release stream names: plausible FICTIONAL product model names with version/model numbers — they should sound marketable and specific, never real trademarks
- 3 library streams must cover genuinely DISTINCT technical subsystem domains of {domain}
- All keys globally unique, max 8 chars, should be intuitive abbreviations
