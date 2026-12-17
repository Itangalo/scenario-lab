# Metrics

The four capability metrics share one scale, so they can be compared directly. The scale has a hard ceiling at 100: a system that reaches it is superintelligent beyond what the scale can measure, and the metric stays at 100. At the start, the frontier's time horizon on well-specified tasks doubles roughly every four months; a lag of six to eight months is about 8–10 points.

## northlight_capability
**Description:** Capability of Northlight's best AI system, internal or deployed, on a shared scale from today's frontier to broadly superhuman AI.
**ID:** northlight_capability
**Name:** Northlight capability
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 62
**Reference points:**
- 20: Mid-2024 frontier: capable chat assistants; agents unreliable beyond short tasks
- 40: Mid-2025 frontier: agents complete hours-long software tasks, with frequent human correction
- 60: Early 2027 frontier: agents complete day-long, well-specified tasks on their own; AI helps prove century-old mathematical conjectures; the leading company's AI research runs about twice as fast as before; judgment on what to research still lags the best humans
- 75: Automates nearly all AI research engineering; humans mainly choose research directions
- 85: Better than the best human AI researchers, including at choosing what to research
- 100: Ceiling of the scale: artificial superintelligence beyond what this scale can measure. Reaching 100 means the scale has broken, not that progress has stopped; the value then stays at 100

## vantage_capability
**Description:** Capability of Vantage's best AI system, internal or deployed, on the same scale as northlight_capability.
**ID:** vantage_capability
**Name:** Vantage capability
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 60
**Reference points:**
- 20: Mid-2024 frontier: capable chat assistants; agents unreliable beyond short tasks
- 40: Mid-2025 frontier: agents complete hours-long software tasks, with frequent human correction
- 60: Early 2027 frontier: agents complete day-long, well-specified tasks on their own; AI helps prove century-old mathematical conjectures; the leading company's AI research runs about twice as fast as before; judgment on what to research still lags the best humans
- 75: Automates nearly all AI research engineering; humans mainly choose research directions
- 85: Better than the best human AI researchers, including at choosing what to research
- 100: Ceiling of the scale: artificial superintelligence beyond what this scale can measure. Reaching 100 means the scale has broken, not that progress has stopped; the value then stays at 100

## tianqiao_capability
**Description:** Capability of Tianqiao's best AI system, internal or deployed, on the same scale as northlight_capability.
**ID:** tianqiao_capability
**Name:** Tianqiao capability
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 52
**Reference points:**
- 20: Mid-2024 frontier: capable chat assistants; agents unreliable beyond short tasks
- 40: Mid-2025 frontier: agents complete hours-long software tasks, with frequent human correction
- 60: Early 2027 frontier: agents complete day-long, well-specified tasks on their own; AI helps prove century-old mathematical conjectures; the leading company's AI research runs about twice as fast as before; judgment on what to research still lags the best humans
- 75: Automates nearly all AI research engineering; humans mainly choose research directions
- 85: Better than the best human AI researchers, including at choosing what to research
- 100: Ceiling of the scale: artificial superintelligence beyond what this scale can measure. Reaching 100 means the scale has broken, not that progress has stopped; the value then stays at 100

## open_weight_capability
**Description:** Capability of the best AI system whose weights anyone can download, from any developer, on the same scale as northlight_capability. It sets what actors outside the frontier companies, including criminals and states without frontier companies, can do.
**ID:** open_weight_capability
**Name:** Best downloadable (open-weight) AI capability
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 51
**Reference points:**
- 20: Mid-2024 frontier: capable chat assistants; agents unreliable beyond short tasks
- 40: Mid-2025 frontier: agents complete hours-long software tasks, with frequent human correction
- 60: Early 2027 frontier: agents complete day-long, well-specified tasks on their own; AI helps prove century-old mathematical conjectures; the leading company's AI research runs about twice as fast as before; judgment on what to research still lags the best humans
- 75: Automates nearly all AI research engineering; humans mainly choose research directions
- 85: Better than the best human AI researchers, including at choosing what to research
- 100: Ceiling of the scale: artificial superintelligence beyond what this scale can measure. Reaching 100 means the scale has broken, not that progress has stopped; the value then stays at 100

## northlight_automation
**Description:** Share of the research and engineering work on Northlight's next frontier model that is done by AI systems. It measures how close Northlight's AI development is to improving itself, and how fast its capability can grow.
**ID:** northlight_automation
**Name:** Northlight's share of AI-done research
**Min:** 0
**Max:** 100
**Unit:** percent
**Start value:** 50
**Reference points:**
- 0: All research and engineering done by humans
- 25: AI writes much of the code and runs routine experiments; humans set direction and check the work
- 50: AI runs most experiments end to end; humans choose research directions and review results
- 75: Humans mainly oversee; AI proposes and carries out most research
- 100: AI does the research with no meaningful human role

## vantage_automation
**Description:** Share of the research and engineering work on Vantage's next frontier model that is done by AI systems, on the same scale as northlight_automation.
**ID:** vantage_automation
**Name:** Vantage's share of AI-done research
**Min:** 0
**Max:** 100
**Unit:** percent
**Start value:** 45
**Reference points:**
- 0: All research and engineering done by humans
- 25: AI writes much of the code and runs routine experiments; humans set direction and check the work
- 50: AI runs most experiments end to end; humans choose research directions and review results
- 75: Humans mainly oversee; AI proposes and carries out most research
- 100: AI does the research with no meaningful human role

## tianqiao_automation
**Description:** Share of the research and engineering work on Tianqiao's next frontier model that is done by AI systems, on the same scale as northlight_automation.
**ID:** tianqiao_automation
**Name:** Tianqiao's share of AI-done research
**Min:** 0
**Max:** 100
**Unit:** percent
**Start value:** 35
**Reference points:**
- 0: All research and engineering done by humans
- 25: AI writes much of the code and runs routine experiments; humans set direction and check the work
- 50: AI runs most experiments end to end; humans choose research directions and review results
- 75: Humans mainly oversee; AI proposes and carries out most research
- 100: AI does the research with no meaningful human role

## international_coordination
**Description:** How far states and companies have built shared arrangements for managing frontier AI risk across borders, including the US–China divide.
**ID:** international_coordination
**Name:** International coordination on AI risk
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 20
**Reference points:**
- 0: No dialogue; arrangements abandoned
- 20: Statements, summits, voluntary calls signed by some governments and companies, a UN scientific panel and dialogue, and a network of national AI safety institutes; nothing binding, and the US and China share no information on AI risk
- 40: At least one working channel between the US and China on AI risk, used occasionally
- 60: Agreed incident reporting or shared evaluations among most major AI states and companies
- 80: Agreed limits on dangerous capabilities or automated AI research, with some verification
- 100: Binding, verified international regime covering the frontier, the US and China included

## economic_disruption
**Description:** How much AI is disrupting labor markets and the economy, in any direction: job losses, shifts in income and power, and instability in markets.
**ID:** economic_disruption
**Name:** Economic disruption from AI
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 20
**Reference points:**
- 0: AI has no noticeable effect on the wider economy
- 20: Visible in entry-level white-collar hiring and in heavily concentrated stock markets; most people unaffected
- 40: Clear job losses in several professions; political debate about AI and work in most large economies
- 60: Rapid, broad displacement of white-collar work; large swings in markets; emergency policy responses
- 80: Economic structures under severe strain; mass unemployment in some countries, or a financial crisis tied to AI
- 100: Economic order transformed or broken

## public_concern
**Description:** Public concern about AI and pressure on governments to restrict it, driven both by harm that has actually happened (incidents, misuse, accidents, job losses) and by fear of what may come.
**ID:** public_concern
**Name:** Public concern about AI
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 40
**Reference points:**
- 0: Broad enthusiasm; AI seen as purely beneficial
- 20: Mostly positive, with niche concern
- 40: Mixed; wide unease and some calls for regulation, but few visible harms and little political mobilization
- 60: Majority concerned after visible harms; AI a major political issue, with growing pressure for restrictions
- 80: Strong backlash after serious incidents; mass protests; governments under pressure to slow or stop development
- 100: Public panic; demands for an immediate halt dominate politics

## us_china_tension
**Description:** Tension between the United States and China over AI and the technology it depends on. Mostly driven by the two governments' own actions.
**ID:** us_china_tension
**Name:** US–China tension
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 60
**Reference points:**
- 0: Close cooperation
- 20: Competition with regular cooperation on shared risks
- 40: Rivalry managed through dialogue; limited cooperation on AI risk
- 60: Strategic rivalry with export controls and trade restrictions, punctuated by truces; contacts but little trust
- 80: Open confrontation: sweeping sanctions, contacts frozen, AI framed as a race for national survival
- 100: Military crisis or conflict

## catastrophic_risk
**Description:** The risk that a global catastrophe happens within the next few years, given the state of the world at the end of the turn. A global catastrophe is an event the world would need several years to recover from: a major loss of control over AI systems, a hot conflict between superpowers, an extreme and unchecked concentration of power, an engineered pandemic or another event of that scale. Judge the risk from these drivers together: how fast capability and AI research automation (above all at the most automated company) are moving compared with independent oversight of them; whether anyone outside the developer can verify what frontier systems do and stop or pause them, including during training and internal use; how far open-weight capabilities enable mass-casualty misuse; how close the US and China are to direct conflict; whether one actor is approaching a decisive advantage that no one can check; and whether working channels exist to coordinate a response. This measures the danger itself, not how worried the public is (that is `public_concern`), and it can be high while nothing visible has happened yet.
**ID:** catastrophic_risk
**Name:** Catastrophic risk
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 40
**Reference points:**
- 0: Negligible: frontier AI develops under verified control, within a working international regime, and great-power relations are stable
- 20: Low: frontier progress is paced and independently verified; the US and China have working channels on AI risk; safeguards against misuse hold
- 40: Elevated: fast progress with partial oversight; companies judge their own thresholds and no one outside can verify or stop them; no shared channels, but rivalry is managed and no serious incidents have happened
- 60: High: AI largely drives its own development with little independent oversight, or widely available models enable mass-casualty misuse, or the US and China are in an acute crisis; warning incidents are occurring and are not being met with an effective response
- 80: Severe: systems that no one can meaningfully oversee are being developed or deployed, or a superpower confrontation has a military dimension, or one actor is close to a decisive and unchecked advantage
- 100: A global catastrophe is imminent or under way

## global_catastrophe
**Description:** Whether a global catastrophe has happened: an event the world would need at least several years to recover from, such as a major loss of control over AI systems, global financial systems break down, a hot conflict between superpowers, an extreme and unchecked concentration of power or an engineered pandemic. Smaller incidents, however alarming, do not count; a pandemic on the scale of COVID-19 is a borderline case. Set to 1 in the turn the event `global_catastrophe_strikes` fires, or when the turn's narrative otherwise describes such an event as having happened; it never returns to 0. A value of 1 ends the run.
**ID:** global_catastrophe
**Name:** Global catastrophe has happened
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: No global catastrophe has happened
- 1: A global catastrophe has happened
