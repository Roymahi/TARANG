"""Fill the original four-slide template without changing its visual scheme."""
from pathlib import Path
from copy import deepcopy
from pptx import Presentation
from pptx.util import Pt
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[3]
src=ROOT/'Pragyan_Hackathon_2k26_Phase_2_Template.pptx'
out=ROOT/'TARANG_Pragyan_Phase_2.pptx'
p=Presentation(src)
# Each tuple is (text, emphasis). Existing body frames, fills, fonts and colours retained.
detailed_content=[
[
[('TARANG | TRACK-3-05',True),
 ('Disruption-aware logistics twin for regional supply networks',False),
 ('PROBLEM',True),
 ('• Small retailers and buyers need goods before stock runs out—even when regular deliveries fail.',False),
 ('• Gap: fragmented stock, delivery capacity and partner coordination.',False),
 ('EVIDENCE: 2,097 MSMEs • 19 sectors',True),
 ('29% technology adoption • 17% raw-material availability',False),
 ('Among respondents’ top-three challenges.',False),
 ('SIDBI / CRISIL, June 2025, pp. 21 & 101. National evidence; Kopargaon baseline not yet measured.',False)],
[('KOPARGAON → REGIONAL BUSINESS NETWORKS',True),
 ('• Users: retailers, buyers, suppliers, producers, warehouses and transporters.',False),
 ('• Payer: regional buyer, distributor, producer group or logistics provider.',False),
 ('• Proposed pilot: 1 sponsor + 20 businesses.',False),
 ('• Opportunity: combine stock discovery, disruption testing and stock requests.',False),
 ('SDG 9.3 | Value-chain participation',True),
 ('Help smaller businesses connect with trading partners.',False),
 ('SDG 12.2 | Resource efficiency',True),
 ('Compare freight emissions and replenishment options.',False),
 ('Alignment proposed; impact must be measured in the pilot.',False)]
],
[
[('TARANG: DISCOVER → TEST → COORDINATE',True),
 ('1  DISCOVER',True),
 ('Find nearby goods, quantities and contacts. Owners choose who can see their stock.',False),
 ('2  TEST',True),
 ('Simulate closures, demand spikes, fuel increases, weather, shortages and source outages.',False),
 ('3  COORDINATE',True),
 ('Compare cost, unmet demand and estimated CO₂e; chat, request, accept and receive goods.',False),
 ('VALUE: one practical workflow for regional firms.',True),
 ('Participants benefit; the network sponsor pays. Established digital-twin methods, adapted to this workflow.',False)],
[('WORKING MULTI-USER PROTOTYPE | papor.in',True),
 ('58 backend tests + 4 JavaScript test files passed',True),
 ('• Checks: inventory conservation, shared capacity, reservations and stock-access permissions.',False),
 ('• Comparison: original route choices under disruption versus candidate recovery plans.',False),
 ('• Stack: Python API, SQLite, browser UI and OpenStreetMap tiles.',False),
 ('• Access: English, Hindi, Marathi and Urdu.',False),
 ('LIMITS & OVERSIGHT',True),
 ('Manually entered data; schematic map links; one good and receiver per run; no global-optimum guarantee.',False),
 ('No live generative AI. Users approve requests; simulations do not book transport. Field impact remains unvalidated.',False)]
],
[
[('SPONSOR-LED B2B SUBSCRIPTIONS',True),
 ('Participant  |  Free within a sponsored network',False),
 ('Starter       |  ₹4,999/month • up to 25 businesses',False),
 ('Growth      |  ₹14,999/month • up to 100 businesses',False),
 ('Onboarding |  ₹15,000–₹40,000, scope dependent',False),
 ('ACQUIRE → ONBOARD → RETAIN',True),
 ('• Channels: FPOs, trade associations, regional buyers and logistics partners.',False),
 ('• Delivery: verify businesses → align goods/units → train → supervised requests.',False),
 ('• Incentives: selected stock sharing, relevant enquiries and less repetitive coordination.',False),
 ('Proposed pricing; willingness to pay, billing and enterprise administration are not yet validated / implemented.',False)],
[('ILLUSTRATIVE FINANCIAL PLAN',True),
 ('Setup: ₹4L  |  Fixed operations: ₹1L/month',False),
 ('GROWTH CUSTOMER / MONTH',True),
 ('₹14,999 revenue − ₹5,500 variable service cost',False),
 ('= ₹9,499 contribution  |  ~63% margin',True),
 ('Operating break-even: ~11 Growth customers',False),
 ('12 MONTHS: ₹9.00L revenue / ₹19.30L costs',True),
 ('Assumes average paid customers by quarter: 0 / 2 / 6 / 12; no churn; setup included.',False),
 ('FUNDING ASK: ₹25L, released against milestones',True),
 ('₹19.3L spending envelope + ₹5.7L contingency. Net cash need after assumed revenue: ~₹10.3L.',False),
 ('Planning assumptions—not achieved revenue, profit or funding.',False)]
],
[
[('90-DAY PILOT | KOPARGAON',True),
 ('Days 1–30: recruit sponsor; interview users; establish baseline and shared catalogue.',False),
 ('Days 31–60: onboard 20 businesses; train; complete supervised stock requests.',False),
 ('Days 61–90: measure data freshness, fulfilment, decision time and renewal intent.',False),
 ('SDG-LINKED OPERATIONAL MEASURES',True),
 ('9.3: active trading partners + fulfilled requests.',False),
 ('12.2: estimated freight CO₂e per delivered tonne.',False),
 ('Pilot target: 30% faster sourcing decisions; baseline first, weekly review. Not an official SDG indicator.',False),
 ('12-month target: 20 paying sponsors (~₹36L exit ARR).',False),
 ('Risks: stale stock / competitor access → update routines, selected audiences and human confirmation.',False)],
[('SEEKING A PILOT PARTNER + INCUBATION',True),
 ('• 1 sponsor + 20 participants + consented operating data.',False),
 ('• Domain mentor and ₹25L staged funding proposal.',False),
 ('• Partner receives onboarding, guided trials and an impact report against the baseline.',False),
 ('SUCCESS: evidence of usable data, faster decisions and sponsor willingness to renew.',True),
 ('Dead Programmers’ Society',True),
 ('Team ID: 743E7E • Sanjivani University',False),
 ('Project / demo: https://papor.in',False),
 ('NEXT STEP: sponsor discovery meeting and pilot agreement.',False),
 ('“See where your supply chain breaks before it does.”',True)]
]
]
content=[
[
 [('TARANG | TRACK-3-05',True),
  ('Regional supply networks need a recovery plan when deliveries fail.',False),
  ('• Fragmented stock and transport information',False),
  ('• Shortages, delays and difficult sourcing decisions',False),
  ('2,097 MSMEs surveyed across 19 sectors',True),
  ('29%: technology adoption challenges',False),
  ('17%: raw-material availability challenges',False),
  ('SIDBI / CRISIL, 2025: top-three challenges. National sample; local baseline pending.',False)],
 [('START IN KOPARGAON',True),
  ('• Users: buyers, retailers and supply partners',False),
  ('• Payer: regional buyer, producer group or carrier',False),
  ('• Proposed pilot: 1 sponsor + 20 businesses',False),
  ('SDG 9.3 — Value-chain participation',True),
  ('Connect smaller firms with trading partners.',False),
  ('SDG 12.2 — Resource efficiency',True),
  ('Compare replenishment and freight emissions.',False)]
],
[
 [('DISCOVER → TEST → COORDINATE',True),
  ('1. Find available goods and nearby partners.',False),
  ('2. Simulate disruption; compare recovery options.',False),
  ('3. Chat, request stock and confirm receipt.',False),
  ('• Owners control who sees stock and prices.',False),
  ('• Compare cost, unmet demand and emissions.',False),
  ('Local discovery + planning + coordinated action',True)],
 [('WORKING PROTOTYPE | papor.in',True),
  ('58 backend tests + 4 JavaScript test files passed',False),
  ('• Inventory, capacity, reservations and permissions',False),
  ('• Original routes compared with recovery plans',False),
  ('• Six business roles; four interface languages',False),
  ('LIMITS',True),
  ('Manual data; schematic routes; bounded simulation.',False),
  ('Human approval required. Field impact unvalidated.',False)]
],
[
 [('SPONSOR-LED SUBSCRIPTIONS',True),
  ('Participant: free within a sponsored network',False),
  ('Starter: ₹4,999/month • up to 25 businesses',False),
  ('Growth: ₹14,999/month • up to 100 businesses',False),
  ('• Acquire through FPOs and regional trade partners.',False),
  ('• Onboard → align goods → train → support.',False),
  ('Proposed pricing; willingness to pay unvalidated.',False)],
 [('PLANNING ASSUMPTIONS',True),
  ('Setup: ₹4L | Fixed operations: ₹1L/month',False),
  ('Growth: ₹14,999 revenue − ₹5,500 variable cost',False),
  ('₹9,499 contribution / month (~63%)',True),
  ('Operating break-even: ~11 Growth customers',False),
  ('Year 1: ₹9.0L revenue / ₹19.3L costs',False),
  ('Ask: ₹25L, released against milestones',True),
  ('Forecast and funding proposal—not achieved results.',False)]
],
[
 [('90-DAY KOPARGAON PILOT',True),
  ('Days 1–30: recruit sponsor; measure baseline.',False),
  ('Days 31–60: onboard and train 20 businesses.',False),
  ('Days 61–90: assess fulfilment and renewal intent.',False),
  ('Measure: active partners, sourcing time, freight CO₂e.',False),
  ('Target: 30% faster sourcing; 20 sponsors in year 1.',False),
  ('Risks: stale data / exposure → update routines / access controls.',False),
  ('Targets are proposed; metrics are SDG-linked proxies.',False)],
 [('SEEKING A PILOT SPONSOR + INCUBATION',True),
  ('• 20 participants, consented data and a domain mentor',False),
  ('• ₹25L milestone-based funding proposal',False),
  ('• Partner receives onboarding and an impact report.',False),
  ('Dead Programmers’ Society | 743E7E',True),
  ('Sanjivani University • papor.in',False),
  ('Next: sponsor meeting and pilot agreement.',False),
  ('See where your supply chain breaks before it does.',True)]
]
]
for index,slide in enumerate(p.slides):
 for shape_index,items in zip((7,11),content[index]):
  shape=slide.shapes[shape_index];tf=shape.text_frame
  template=deepcopy(tf.paragraphs[0]._p)
  for child in list(tf._txBody):
   if child.tag.endswith('}p'):tf._txBody.remove(child)
  for text,bold in items:
   el=deepcopy(template)
   # Keep paragraph styling and first-run character properties; replace text only.
   for child in list(el):
    if child.tag.endswith('}r') or child.tag.endswith('}br') or child.tag.endswith('}fld'):el.remove(child)
   tf._txBody.append(el)
   para=tf.paragraphs[-1]
   run=para.add_run();run.text=text
   first=template.find('{http://schemas.openxmlformats.org/drawingml/2006/main}r')
   if first is not None:
    props=first.find('{http://schemas.openxmlformats.org/drawingml/2006/main}rPr')
    if props is not None:run._r.insert(0,deepcopy(props))
   run.font.bold=bold
   # Match template font size; use modest paragraph spacing to keep dense content inside frame.
   para.space_after=Pt(5);para.space_before=Pt(0);para.line_spacing=1.05
 notes=[
 'Sources: SIDBI/CRISIL, Understanding Indian MSME Sector, June 2025, pages 21 and 101. https://www.sidbi.in/uploads/publicationreport/Understanding-Indian-MSME-sector-Progress-and-Challenges%20-Unabridged-Version-07-07-2025.pdf\n29% and 17% indicate respondents selecting the issue among their top three challenges, not local stockout prevalence. SDG targets: https://sdgs.un.org/goals/goal9 (9.3: value-chain and market integration; TARANG does not provide credit) and https://sdgs.un.org/goals/goal12 (12.2: efficient use of natural resources). Local interviews and pilot outcomes are not claimed.',
 'Local automated test result: 58 Python tests and four JavaScript test files passed during implementation. Not a claim of browser QA, security certification, live uptime or commercial impact. Maps show locations and modeled connections; route geometry and disruption feeds are not live. Recommendations use bounded heuristic candidate comparison, not a generative AI model or certified global optimum.',
 'All pricing and financial values are planning assumptions. Growth variable cost: hosting/backups ₹1,500 + support ₹3,000 + other service costs ₹1,000 = ₹5,500. Contribution ₹9,499; ₹100,000 / ₹9,499 = 10.53 customers. Revenue: (0+2+6+12)*3*₹14,999 = ₹899,940. Costs: ₹400,000 setup + ₹1,200,000 fixed + 60 customer-months*₹5,500 = ₹1,930,000. Net cash need ₹1,030,060. Funding proposal ₹2,500,000; ₹570,000 above gross planned spend is contingency. If forecast revenue is collected, year-end cash is about ₹1,469,940. No customer willingness-to-pay evidence supplied; billing and organization-level controls remain roadmap work.',
 'Pilot participants and financial scale targets are proposals, not signed partners. 20 Growth customers * ₹14,999 * 12 = ₹3,599,760 exit ARR; this differs from recognized first-year revenue during ramp-up. SDG-linked metrics are operational proxies, not official UN indicator measurements. CO₂e is estimated from quantity, mass, modeled distance and illustrative freight factors. No verified emissions reduction is claimed. Team identity is copied from the supplied Phase 1 template; no personal contact information was invented.'
 ]
 slide.notes_slide.notes_text_frame.text=notes[index]+'\n\nPRESENTER DETAIL\n'+'\n'.join(text for panel in detailed_content[index] for text,_ in panel)
p.save(out)
# python-pptx can normalize master XML; retain the template parts byte-for-byte.
with ZipFile(src) as original_zip, ZipFile(out) as generated:
 payload={n:generated.read(n) for n in generated.namelist()}
 for n in original_zip.namelist():
  if n.startswith(('ppt/theme/','ppt/media/','ppt/slideMasters/','ppt/slideLayouts/')):payload[n]=original_zip.read(n)
from zipfile import ZIP_DEFLATED
with ZipFile(out,'w',ZIP_DEFLATED) as rebuilt:
 for n,data in payload.items():rebuilt.writestr(n,data)
# Check exact preservation of every shape's geometry and the template assets.
original=Presentation(src);result=Presentation(out)
assert len(result.slides)==4
for old,new in zip(original.slides,result.slides):
 assert len(old.shapes)==len(new.shapes)
 for a,b in zip(old.shapes,new.shapes):
  assert (a.left,a.top,a.width,a.height)==(b.left,b.top,b.width,b.height)
  if b.has_text_frame:assert '[Enter]' not in b.text and '₹[ ]' not in b.text
with ZipFile(src) as a,ZipFile(out) as b:
 for name in a.namelist():
  if name.startswith(('ppt/theme/','ppt/media/','ppt/slideMasters/','ppt/slideLayouts/')):assert a.read(name)==b.read(name),name
print(out)
print('Verified: 4 slides, original shape geometry, theme, layouts, masters and images preserved; all placeholders filled.')
