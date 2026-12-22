from pathlib import Path
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN
import shutil
R=Path(__file__).resolve().parents[3]
p=Presentation();p.slide_width=Inches(13.3333);p.slide_height=Inches(7.5)
N='12263F';T='00878C';I='283440';M='6A7780';L='DCE5E8';W='FFFFFF';P='F2F7FA';RED='A54F46'
def tx(s,x,y,w,h,t,size=24,c=I,b=False,align=None):
 sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));f=sh.text_frame;f.word_wrap=True
 f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0
 for j,line in enumerate(t.split('\n')):
  q=f.paragraphs[0] if j==0 else f.add_paragraph();q.text=line;q.space_after=Pt(5)
  if align is not None:q.alignment=align
  for r in q.runs:r.font.name='Aptos';r.font.size=Pt(size);r.font.bold=b;r.font.color.rgb=RGBColor.from_string(c)
 return sh

def line(s,x1,y1,x2,y2,c=L,width=1):
 sh=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2));sh.line.color.rgb=RGBColor.from_string(c);sh.line.width=Pt(width);return sh

def block(s,x,y,w,h,c):
 sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(c);sh.line.fill.background();return sh

def circle(s,x,y,d,c=T):
 sh=s.shapes.add_shape(MSO_SHAPE.OVAL,Inches(x),Inches(y),Inches(d),Inches(d));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(c);sh.line.fill.background();return sh

def page(label,title=None,dark=False,notes=''):
 s=p.slides.add_slide(p.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string(N if dark else W)
 tx(s,.7,.35,11,.3,label.upper(),11,'9ED5CD' if dark else T,True)
 if title:tx(s,.7,1.0,11.9,1.35,title,35,W if dark else N,True)
 line(s,.7,6.96,12.6,6.96,'385063' if dark else L)
 tx(s,.7,7.08,10,.2,'TARANG   /   TRACK 3–05   /   Dead Programmers’ Society',9,'B6C4CD' if dark else M)
 tx(s,12,7.04,.6,.25,f'{len(p.slides):02}',11,'B6C4CD' if dark else M,align=PP_ALIGN.RIGHT)
 s.notes_slide.notes_text_frame.text=notes
 return s

def foot(s,t):tx(s,.7,6.45,11.9,.35,t,11,M)

s=page('The question',dark=True,notes='Pause after the question. Do not start with algorithms or a list of features. Ask the audience to imagine their own business needing a reliable replacement supplier.')
tx(s,.8,1.5,11.5,2.9,'Your supplier cannot deliver.\nWho do you call next?',49,W,True)
line(s,.85,5.1,2.05,5.1,T,4)
tx(s,2.35,4.88,9.6,1,'And how do you know their goods will arrive in time?',24,'D6E3E8')

s=page('Our starting point','A phone number is only the first answer.',notes='Our gap hypothesis is that availability, transport feasibility and commitments must be considered together. We have not established how often local businesses struggle with this; that requires interviews.')
for j,(a,b) in enumerate([('STOCK','Do they have enough?'),('TIME','Can it arrive before I run out?'),('COST','What will the whole delivery cost?'),('COMMITMENT','Has anyone actually reserved it?')]):
 y=2.45+j*.85;tx(s,.8,y,2.35,.4,a,13,T,True);tx(s,3.3,y-.06,9,.55,b,27,N);line(s,.8,y+.63,12.3,y+.63)

s=page('A hypothetical Kopargaon restaurant','Five days of rice. A seven-day interruption.',notes='Illustrative example only. Opening stock100kg; demand20kg/day; total demand140kg across7 days. No replenishment means40kg unmet. This is an institutional buyer, so the impact is rice shortage rather than assumed lost revenue.')
tx(s,.8,2.5,3.1,1.3,'100 kg',57,T,True);tx(s,.85,3.8,3.1,.5,'in stock • 20 kg/day',20,M)
for d in range(7):
 x=4.6+d*1.06;block(s,x,2.7,.84,1.1,T if d<5 else RED);tx(s,x,4,.9,.4,f'Day {d+1}',12,M,align=PP_ALIGN.CENTER)
tx(s,4.6,4.85,7.4,.9,'40 kg still needed',36,RED,True)
foot(s,'Illustrative arithmetic. No customer loss or real-world impact is claimed.')

s=page('The approach','Put stock and delivery constraints in the same model.',notes='These nodes are illustrative businesses, not verified Kopargaon locations. Edges represent modelled connections, not road geometry. TARANG represents directed links with distance, capacity, cost and travel time.')
# A network diagram, explicitly schematic rather than a pretend map.
for a,b,c in [((2.1,3.1),(10.5,3.8),RED),((2.1,5.3),(6.5,5.3),T),((6.5,5.3),(10.5,3.8),T),((6.5,2.7),(10.5,3.8),T)]:line(s,*a,*b,c,3)
for x,y,label in [(2.1,3.1,'Usual supplier'),(2.1,5.3,'Alternative supplier'),(6.5,5.3,'Warehouse'),(6.5,2.7,'Local stock'),(10.5,3.8,'Restaurant')]:
 circle(s,x-.12,y-.12,.24,N);tx(s,x-1.35,y+.25,2.7,.6,label,18,N,True,PP_ALIGN.CENTER)
block(s,4.35,3.05,2.2,.55,W);tx(s,4.35,3.12,2.2,.4,'Route unavailable',15,RED,True)
foot(s,'Illustrative supply network • Entered by participating businesses; no live road-routing claim.')

s=page('Compare before committing','Which option covers the 40 kg gap?',notes='Hypothetical options: urgent shortfall must be met by start of day6. A arrives day8 and misses deadline. B and C each have20kg, arrive day6, and together cover40kg assuming sufficient capacity. Costs and availability are illustrative, not system-generated quotes.')
cols=[.8,4.2,6.5,8.7];heads=['OPTION','AVAILABLE','ARRIVAL','COVERS THE GAP?']
for x,t in zip(cols,heads):tx(s,x,2.45,3,.4,t,12,T,True)
rows=[('Usual supplier','40 kg','Day 8','Too late'),('Supplier B','20 kg','Day 6','Partly'),('Warehouse C','20 kg','Day 6','Partly'),('B + C','40 kg','Day 6','Yes, if capacity allows')]
for j,row in enumerate(rows):
 y=3+j*.64
 if j==3:block(s,.65,y-.1,12.0,.65,P)
 for k,(x,t) in enumerate(zip(cols,row)):tx(s,x,y,3.9 if k==3 else 2.9,.45,t,18,T if j==3 else I,j==3)
 line(s,.8,y+.48,12.3,y+.48)
foot(s,'Illustrative options • Enough stock is necessary; arrival time and route capacity also matter.')

s=page('Where TARANG helps','Three decisions. One place to make them.',notes='These are navigation instructions for the real prototype rather than screenshots. Show the application live here if time permits. Do not call a forecast a booking.')
for j,(num,title,body) in enumerate([('01','Find goods','Nearby businesses\nStock and contacts'),('02','Test disruption','Scenario lab\nCompare recovery plans'),('03','Request stock','Chat and requests\nAccept, then confirm receipt')]):
 x=.8+j*4.15;tx(s,x,2.65,1,.75,num,40,T,True);tx(s,x,3.65,3.7,.6,title,27,N,True);tx(s,x,4.55,3.7,1.15,body,20,M)
foot(s,'Live demo: papor.in • Six business roles • English, Hindi, Marathi and Urdu')

s=page('Why shared state matters','100 bags cannot become two promises of 80.',notes='Illustrative reservation example. First request80 accepted from100 available leaves20. A second80-unit acceptance fails stock validation. Pending requests alone do not reserve stock. This illustrates why a database transaction matters beyond advice from a standalone prompt.')
tx(s,.8,2.7,4,1.2,'100 → 20',54,T,True);tx(s,.85,4.05,4.2,.9,'First request accepted:\n80 bags reserved.',23,N)
line(s,5.4,2.65,5.4,5.7,L,2)
tx(s,6.1,2.9,6.3,.8,'Second request: 80 bags',29,N,True);tx(s,6.1,4,6.1,1.4,'Only 20 remain available.\nThe system rejects over-reservation.',24,RED)
foot(s,'Simulation is a preview. Stock changes only through the request and inventory workflows.')

s=page('A reason businesses might hesitate','“Why should my competitor see my stock?”',notes='Current implemented business-wide policies: all signed-in accounts, explicit selected accounts, private. API checks cover stock discovery, supplier lookup, simulations and requests. Contacts and location stay public to signed-in users. Existing historical transactions remain with parties. Audience permission is not viewer activity.')
tx(s,.85,2.65,5.2,1.25,'Let the owner decide.',34,T,True)
for j,t in enumerate(['All signed-in businesses','Only selected businesses','Only my business']):
 y=2.65+j*.95;circle(s,7.1,y+.08,.18,T if j==1 else L);tx(s,7.55,y,4.9,.65,t,25,N,j==1)
tx(s,.85,4.5,5.1,1.0,'Permission is enforced in the API,\nnot just hidden in the interface.',21,M)
foot(s,'Already downloaded information cannot be recalled. Account verification remains a production need.')

s=page('Evidence, not a local survey','The need is supported. Local adoption is still a question.',notes='SIDBI / CRISIL2025 Understanding Indian MSME Sector, pp21 and101: sample2097 across19 sectors. 29% technology adoption,17% raw-material availability among top3 challenges. https://www.sidbi.in/uploads/publicationreport/Understanding-Indian-MSME-sector-Progress-and-Challenges%20-Unabridged-Version-07-07-2025.pdf . These are national sample findings; no local prevalence claim.')
for j,(label,value) in enumerate([('Technology adoption',29),('Raw-material availability',17)]):
 y=2.75+j*1.35;tx(s,.85,y,4.3,.5,label,24,N);block(s,5.4,y+.05,value/30*5.7,.4,T);tx(s,11.4,y-.08,1.1,.6,f'{value}%',28,T,True)
tx(s,.85,5.65,11.5,.55,'2,097 MSMEs  /  19 sectors  /  SIDBI–CRISIL, 2025',19,M)
foot(s,'Respondents selecting an issue among their top three challenges. Kopargaon interviews are the next step.')

s=page('What we built','A small working system—not a live prediction service.',notes='Python standard-library API, SQLite, browser JavaScript, OpenStreetMap tiles. Directed simple-path search max12 paths/source,3 legs/path,240 dispatches/candidate; current finite stock with per-day capacity. Heuristic ranking by cost, unmet quantity, emissions. Tests58Python and4JSfiles last verified in local environment; not production QA.')
for x,title,items in [( .85,'IMPLEMENTED',['Shared inventory + permissions','Directed transport network','Daily stock simulation','Candidate recovery comparison']), (7.0,'NOT CLAIMED',['Live weather or GPS feeds','Verified road geometry','A global optimum','Proven customer savings'])]:
 tx(s,x,2.6,5.2,.5,title,14,T,True)
 for j,t in enumerate(items):tx(s,x,3.35+j*.6,5.4,.5,t,22,N)
foot(s,'Local checks passed: 58 backend tests and four JavaScript test files. No generative AI integration yet.')

s=page('Positioning','The opportunity is in connecting the workflow.',notes='Existing systems already provide many adjacent capabilities. Zoho warehouse operations: https://www.zoho.com/us/inventory/help/warehouses/warehouse-operations.html ; ONDC https://www.ondc.org/pages/about-us.html ; anyLogistix digital twins https://www.anylogistix.com/features/supply-chain-digital-twins/ . No unique-invention or universal feature-absence claim.')
rows=[('Inventory tools','What stock do I hold?'),('Commerce networks','Who can I trade with?'),('Supply-chain twins','What happens under disruption?'),('TARANG’s proposed fit','Bring these decisions into a regional workflow.')]
for j,(a,b) in enumerate(rows):
 y=2.55+j*.85;tx(s,.85,y,3.7,.55,a,21,T,j==3);tx(s,4.65,y,7.7,.65,b,24,N,j==3);line(s,.85,y+.67,12.35,y+.67)
foot(s,'Differentiation to validate: usability, reliable partner data and practical coordination for smaller firms.')

s=page('Who pays?','Start with an organization that already has partners.',notes='Sponsor-led operating hypothesis: regional buyer/distributor, producer group/FPO or logistics provider. Smaller firms join sponsor network. Sponsor does not override others’ visibility choices. SaaS subscription plus scoped onboarding; enterprise organization billing not implemented yet.')
tx(s,.85,2.7,5.1,2.1,'A buyer.\nA producer group.\nA logistics provider.',30,T,True)
line(s,6.1,2.65,6.1,5.95)
tx(s,6.7,2.8,5.5,.7,'Sponsor the network.',28,N,True)
tx(s,6.7,3.8,5.5,1.6,'TARANG provides onboarding,\nplanning and support.\nParticipants control their stock data.',23,I)
foot(s,'Proposed model • Pilot partner and willingness to pay have not yet been validated.')

s=page('Commercial hypothesis','Price for coordination—not for every message.',notes='Proposed tier scope: participant free under sponsor; Starter4999/month up to25active businesses; Growth14999/month up to100. Onboarding15000–40000 depending data cleanup/training. Pricing not validated; billing entitlement enforcement roadmap. Growth variable costs5500=1500hosting+3000support+1000other. Contribution9499~63%, before fixed expense/tax; fixed1L requires11 customers.')
for j,(name,price,scope) in enumerate([('Participant','Free','Sponsored access'),('Starter','₹4,999 / month','Up to 25 businesses'),('Growth','₹14,999 / month','Up to 100 businesses')]):
 y=2.55+j*.83;tx(s,.85,y,2.5,.5,name,22,N,True);tx(s,3.8,y,4.1,.5,price,25,T,True);tx(s,8.3,y,4,.5,scope,19,M);line(s,.85,y+.6,12.3,y+.6)
tx(s,.85,5.48,11.5,.65,'Growth illustration: ₹14,999 − ₹5,500 = ₹9,499 contribution',23,N)
foot(s,'Planning assumptions only • Variable service cost excludes fixed overhead and tax.')

s=page('The next 90 days','Prove the data is useful before expanding the network.',notes='Proposed pilot1sponsor20businesses, no signed partner claims. Days1–30 baseline interviews and catalogue alignment. Days31–60 guided onboarding and requests. Days61–90 measure decision time, freshness,fulfilment and renewal intent. No invented success percentages.')
for j,(days,a,b) in enumerate([('01–30','Find the pilot sponsor','Interview partners; measure today’s process.'),('31–60','Run supervised transactions','Train 20 businesses; track data freshness.'),('61–90','Make a renewal decision','Measure fulfilment, decision time and usage.')]):
 y=2.5+j*1.18;tx(s,.85,y,2.1,.7,days,35,T,True);tx(s,3.35,y,8.8,.55,a,26,N,True);tx(s,3.35,y+.57,8.8,.5,b,19,M)
foot(s,'The pilot’s result may change the product, the pricing or the target customer.')

s=page('SDG alignment','Two relevant targets. Two things to measure.',notes='UN9.3: access of smaller enterprises to value chains and markets, https://sdgs.un.org/goals/goal9 . TARANG does not provide lending. UN12.2: efficient use of natural resources, https://sdgs.un.org/goals/goal12 . Emission estimate uses assumptions and freight factors. Operational proxies not official UN indicators; no verified sustainability impact.')
for j,(num,title,metric) in enumerate([('9.3','Value-chain participation','Active trading partners\nFulfilled requests'),('12.2','Resource efficiency','Estimated freight CO₂e\nper delivered tonne')]):
 x=.85+j*6.25;tx(s,x,2.55,5.4,1.05,num,58,T,True);tx(s,x,3.85,5.4,.7,title,26,N,True);tx(s,x,4.85,5.4,1.1,metric,22,M)
foot(s,'Measure against a pilot baseline. These are SDG-linked operating measures—not achieved impact claims.')

s=page('The ask',dark=True,notes='Proposed funding envelope25L milestone-based: setup4L; operating spend15.3L; contingency5.7L. Forecast first-year revenue9L, costs19.3L, net cash need10.3L assuming average customers0,2,6,12 each quarter and timely payment. Funding not secured. Primary immediate ask one pilot sponsor,20businesses,consented data and domain mentor. Team743E7E Sanjivani University.')
tx(s,.85,1.45,11.5,1.7,'Let us test this with\nyour supply network.',43,W,True)
tx(s,.85,3.65,11.3,.75,'1 pilot sponsor. 20 businesses. 90 days.',31,'9ED5CD',True)
tx(s,.85,4.85,10.8,.9,'Seeking a domain mentor and milestone-based funding.\nProposed funding envelope: ₹25 lakh.',22,'D6E3E8')
tx(s,.85,6.15,11,.4,'Dead Programmers’ Society  •  743E7E  •  Sanjivani University  •  papor.in',14,W)

old=R/'TARANG_Presentation_Story.pptx'
if old.exists() and not (R/'tarang/docs/pitch/TARANG_Presentation_Story_previous.pptx').exists():shutil.copy2(old,R/'tarang/docs/pitch/TARANG_Presentation_Story_previous.pptx')
out=R/'TARANG_Presentation_Revised.pptx';p.save(out);shutil.copy2(out,old)
for i,s in enumerate(p.slides):
 words=sum(len(a.text.split()) for a in s.shapes if a.has_text_frame)
 assert words<95,(i,words)
 for a in s.shapes:
  assert a.left>=0 and a.top>=0
  assert a.left+a.width<=p.slide_width+2000,(i,'width')
  assert a.top+a.height<=p.slide_height+2000,(i,'height')
print(out)
print(f'{len(p.slides)} slides; geometry and text density checks passed.')
