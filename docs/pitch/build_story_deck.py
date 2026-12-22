from pathlib import Path
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from io import BytesIO
R=Path(__file__).resolve().parents[3]
p=Presentation(R/'Pragyan_Hackathon_2k26_Phase_2_Template.pptx')
logos=[s.image.blob for s in p.slides[0].shapes if s.shape_type==13]
for sid in list(p.slides._sldIdLst):p.part.drop_rel(sid.rId);p.slides._sldIdLst.remove(sid)
N='12263F';T='00878C';B='205B8C';G='F2F7FA';I='283440';M='5D6D7D';W='FFFFFF';RED='A94C45'
def text(s,x,y,w,h,value,size=23,color=I,bold=False,align=None):
 a=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=a.text_frame;tf.word_wrap=True;tf.margin_left=0;tf.margin_right=0;tf.margin_top=0;tf.margin_bottom=0
 for i,line in enumerate(value.split('\n')):
  q=tf.paragraphs[0] if i==0 else tf.add_paragraph();q.text=line;q.space_after=Pt(10)
  if align is not None:q.alignment=align
  for r in q.runs:r.font.name='Aptos';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
 return a

def rect(s,x,y,w,h,color=G):
 a=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h));a.fill.solid();a.fill.fore_color.rgb=RGBColor.from_string(color);a.line.fill.background();return a

def slide(title,section='TARANG',note=''):
 s=p.slides.add_slide(p.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string(W)
 text(s,.65,.35,10,.3,section,12,T,True);text(s,.65,.93,12,1.2,title,34,N,True)
 text(s,.65,7.05,10,.25,'TARANG  •  Dead Programmers’ Society  •  Sanjivani University',10,M)
 text(s,11.8,7.02,.85,.3,f'{len(p.slides):02}',12,T,True,PP_ALIGN.RIGHT)
 s.notes_slide.notes_text_frame.text=note
 return s

def card(s,x,y,w,value,label,sub='',color=T):
 rect(s,x,y,w,2.4);text(s,x+.25,y+.22,w-.5,.85,value,38,color,True);text(s,x+.25,y+1.1,w-.5,.65,label,20,N,True)
 if sub:text(s,x+.25,y+1.84,w-.5,.45,sub,13,M)

def flow(s,labels,y=3.0):
 n=len(labels);w=(11.8-(n-1)*.45)/n
 for j,(a,b) in enumerate(labels):
  x=.75+j*(w+.45);rect(s,x,y,w,1.9);text(s,x+.2,y+.2,w-.4,.5,a,24,T,True);text(s,x+.2,y+.85,w-.4,.85,b,17,N)
  if j<n-1:text(s,x+w+.05,y+.55,.35,.5,'→',25,T)

def caption(s,value):text(s,.75,6.25,11.8,.55,value,15,M)

s=slide('What happens when your usual\nsupplier cannot deliver?', 'THE QUESTION')
flow(s,[('Stock runs low','Business still needs goods'),('Delivery fails','Normal plan no longer works'),('What next?','Find a feasible alternative')],3.05)
caption(s,'The decision: who has stock, can it arrive in time, and at what cost?')

s=slide('Start with the decision—not the dashboard.','OUR APPROACH')
flow(s,[('SEE','Available goods + partners'),('TEST','Disruption + consequences'),('ACT','Compare + coordinate')])
caption(s,'TARANG combines regional stock discovery, scenario planning and stock requests.')

s=slide('The problem has an Indian evidence base.','WHY THIS MATTERS', 'SIDBI/CRISIL, June 2025, Understanding Indian MSME Sector, pp.21 and101. https://www.sidbi.in/uploads/publicationreport/Understanding-Indian-MSME-sector-Progress-and-Challenges%20-Unabridged-Version-07-07-2025.pdf . Percentages are respondents selecting an issue among their top three challenges. Not Kopargaon-specific prevalence.')
card(s,.75,2.8,3.65,'2,097','MSMEs surveyed','Across 19 sectors');card(s,4.85,2.8,3.65,'29%','Technology adoption','Among top-three challenges');card(s,8.95,2.8,3.65,'17%','Material availability','Among top-three challenges')
caption(s,'SIDBI / CRISIL, 2025 • National survey; local baseline still to be measured.')

s=slide('One regional network. Six business roles.','WHO USES TARANG')
roles=[('Producer','Ready goods'),('Supplier','Available supply'),('Warehouse','Stock + transfers'),('Transporter','Routes + capacity'),('Retailer','Buy for resale'),('Buyer','Buy for operations')]
for j,(a,b) in enumerate(roles):
 x=.75+(j%3)*4.1;y=2.45+(j//3)*1.7;rect(s,x,y,3.65,1.35);text(s,x+.2,y+.2,3.25,.4,a,24,T,True);text(s,x+.2,y+.72,3.25,.4,b,18,N)
caption(s,'Initial geography: Kopargaon, Maharashtra. Businesses maintain their own data.')

s=slide('Find stock. Then test whether it can reach you.','THE WORKFLOW')
flow(s,[('List','Goods, quantities\nand access'),('Discover','Nearby partners\nand contacts'),('Simulate','Demand, routes\nand shortages'),('Compare','Cost, timing\nand emissions')])
caption(s,'A nearby supplier is not automatically a feasible supplier.')

s=slide('Five days of stock. Seven days of disruption.','ILLUSTRATIVE BUYER SCENARIO', 'Hypothetical arithmetic example, not a measured customer outcome. 100 kg opening stock / 20 kg daily demand = 5 days coverage. With seven days demand and no arrivals, shortage is 40 kg. This is not a promise of actual simulator output under different travel assumptions.')
card(s,.75,2.8,3.65,'100 kg','Rice in stock','20 kg needed each day');card(s,4.85,2.8,3.65,'7 days','Delivery unavailable','No other arrivals assumed');card(s,8.95,2.8,3.65,'40 kg','Unmet demand','Two days of requirements',RED)
caption(s,'Illustrative scenario • Buyer impact is unmet quantity, not an invented revenue loss.')

s=slide('Recovery is more than the shortest route.','COMPARE OPTIONS')
flow(s,[('Alternative supply','Is enough stock available?'),('Feasible transport','Can it arrive before demand?'),('Practical trade-off','Cost + shortage + CO₂e')])
caption(s,'Bounded candidate comparison; no guarantee of a global optimum.')

s=slide('Turn a decision into a coordinated request.','FROM PLAN TO ACTION')
flow(s,[('REQUEST','Buyer asks for goods'),('ACCEPT','Supplier reserves stock'),('RECEIVE','Buyer confirms arrival')])
caption(s,'Simulation does not reserve stock. Payment and delivery remain business-to-business arrangements.')

s=slide('Your stock. Your audience.','TRUST & DATA SHARING')
card(s,.75,2.8,3.65,'All','Signed-in businesses','Includes future accounts');card(s,4.85,2.8,3.65,'Selected','Chosen partners','Explicit business allowlist');card(s,8.95,2.8,3.65,'Private','Only your business','Stock stays hidden')
caption(s,'Backend-enforced access • Prior downloads and historical trade records cannot be recalled.')

s=slide('A working model behind every recommendation.','TECHNOLOGY')
flow(s,[('DATA','Stock + directed links'),('SIMULATE','Daily demand + arrivals'),('COMPARE','Feasible recovery plans')])
text(s,.85,5.35,11.7,.5,'Python API  •  SQLite  •  Browser UI  •  OpenStreetMap',20,B,True)
caption(s,'Current engine is deterministic. No live generative AI or automated road-routing claim.')

s=slide('Tested in software. Ready for field validation.','PROOF OF WORK')
card(s,.75,2.8,3.65,'58','Backend tests passed','Calculations + access controls');card(s,4.85,2.8,3.65,'4','JavaScript test files','Engine, presentation, map, i18n');card(s,8.95,2.8,3.65,'NEXT','Kopargaon pilot','Usability + real outcomes')
caption(s,'Local test results • No verified customer savings, load-test results or paid adoption claimed.')

s=slide('Sell to the network sponsor.','B2B OPERATING MODEL')
flow(s,[('SPONSOR','Buyer, producer group\nor logistics provider'),('PARTICIPANTS','Join through the\nsponsored network'),('TARANG','Onboarding, planning\nand support')])
caption(s,'Businesses retain stock-sharing control. Sponsor payment does not override permissions.')

s=slide('Simple subscription tiers.','PROPOSED PRICING')
card(s,.75,2.8,3.65,'Free','Participant','Within a sponsored network');card(s,4.85,2.8,3.65,'₹4,999','Starter / month','Up to 25 active businesses');card(s,8.95,2.8,3.65,'₹14,999','Growth / month','Up to 100 active businesses')
caption(s,'Proposed tiers • Willingness to pay and subscription administration remain to be validated / built.')

s=slide('Economics that can be tested in a pilot.','ILLUSTRATIVE MONTHLY ECONOMICS', 'Growth assumptions: revenue 14999, variable service costs 5500 = contribution9499 (63.3%). Hosting/backups1500; support3000; other1000. Fixed operating budget100000 /9499=10.53, rounded up11 customers. Excludes tax; setup budget separate; not actual achieved margins.')
card(s,.75,2.65,3.65,'₹14,999','Growth revenue','Per customer / month');card(s,4.85,2.65,3.65,'₹5,500','Variable service cost','Planning assumption');card(s,8.95,2.65,3.65,'₹9,499','Contribution','~63% before fixed costs')
caption(s,'~11 Growth customers cover an assumed ₹1 lakh monthly fixed operating cost.')

s=slide('Start small. Measure. Then expand.','90-DAY ROLL-OUT')
flow(s,[('DAYS 1–30','Recruit sponsor\nEstablish baseline'),('DAYS 31–60','Onboard 20 businesses\nTrain + trial requests'),('DAYS 61–90','Measure fulfilment\nReview renewal intent')])
caption(s,'Proposed pilot • Scale only after data freshness and usefulness are demonstrated.')

s=slide('Relevant SDGs. Measurable operating outcomes.','SUSTAINABILITY', 'UN target9.3: https://sdgs.un.org/goals/goal9 . Focus is value-chain/market participation, not lending. Target12.2: https://sdgs.un.org/goals/goal12 . Metrics here are operational proxies, not official SDG indicators. Freight emissions estimated with declared factors; no proven carbon savings.')
rect(s,.75,2.65,5.7,2.85);text(s,1,2.9,5.2,.65,'SDG 9.3',32,T,True);text(s,1,3.7,5.2,.6,'Value-chain participation',23,N,True);text(s,1,4.5,5.2,.65,'Measure: active partners + fulfilled requests',18)
rect(s,6.85,2.65,5.7,2.85);text(s,7.1,2.9,5.2,.65,'SDG 12.2',32,T,True);text(s,7.1,3.7,5.2,.6,'Resource efficiency',23,N,True);text(s,7.1,4.5,5.2,.65,'Measure: estimated freight CO₂e / tonne',18)
caption(s,'Alignment, not achieved impact • Establish the baseline before claiming improvement.')

s=slide('Make the pilot credible before making it bigger.','LIMITS & NEXT STEPS')
flow(s,[('DATA QUALITY','User updates today\nFreshness checks next'),('SECURITY','Access controls today\nAudit + restore drills next'),('DEPLOYMENT','Single database today\nLoad-tested scaling next')])
caption(s,'Maps are schematic; forecasts require human review. Offline edits are not automatically merged.')

s=slide('Help us answer the question in the real world.','THE ASK')
card(s,.75,2.7,3.65,'1','Pilot sponsor','Kopargaon network');card(s,4.85,2.7,3.65,'20','Participating businesses','Proposed pilot cohort');card(s,8.95,2.7,3.65,'₹25L','Staged funding proposal','Milestone-based release')
text(s,.85,5.55,11.6,.55,'See where your supply chain breaks before it does.',25,T,True)
caption(s,'Dead Programmers’ Society • Team 743E7E • Sanjivani University • papor.in')
s.notes_slide.notes_text_frame.text='Funding proposal: ₹4L setup + ₹15.3L first-year operations = ₹19.3L gross spending plan; ₹5.7L contingency against a ₹25L funding envelope. Revenue scenario approximately ₹9L, leaving net cash requirement approximately ₹10.3L. These are assumptions, not investment secured. Request also includes a domain mentor and consented pilot operating data.'
# Small original institution logo; restrained branding without adding new visual themes.
for s in p.slides:
 if logos:s.shapes.add_picture(BytesIO(logos[0]), Inches(11.65), Inches(.15), width=Inches(1.05))
 if not s.notes_slide.notes_text_frame.text.strip():s.notes_slide.notes_text_frame.text='TARANG working prototype and proposed operating model. All commercial, pilot and funding figures are assumptions or targets, not validated adoption. Existing template-derived palette and Aptos typography retained in this separate story-led deck.'
out=R/'TARANG_Presentation_Story.pptx';p.save(out)
print(out)
for i,s in enumerate(p.slides):
 count=sum(len(sh.text.split()) for sh in s.shapes if sh.has_text_frame)
 assert count<90,(i,count)
 for sh in s.shapes:
  assert sh.left+sh.width<=p.slide_width+1000
  assert sh.top+sh.height<=p.slide_height+1000
print(f'Checked {len(p.slides)} slides: under 90 words each; all shapes within slide bounds.')
