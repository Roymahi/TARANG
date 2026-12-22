from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
ROOT=Path(__file__).resolve().parents[3]
p=Presentation(ROOT/'Pragyan_Hackathon_2k26_Template.pptx')
NAVY='12263F';TEAL='00878C';BLUE='205B8C';INK='283440';PALE='F2F7FA'
def box(sl,x,y,w,h,text,size=16,color=INK,bold=False,fill=None):
 s=sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
 if fill:s.fill.solid();s.fill.fore_color.rgb=RGBColor.from_string(fill)
 tf=s.text_frame;tf.word_wrap=True;tf.margin_left=Inches(.06);tf.margin_right=Inches(.06);tf.margin_top=Inches(.03);tf.margin_bottom=0
 for j,line in enumerate(text.split('\n')):
  a=tf.paragraphs[0] if j==0 else tf.add_paragraph();a.text=line;a.space_after=Pt(9)
  for r in a.runs:r.font.name='Aptos';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
 return s

def panel(i,side,title):
 sl=p.slides[i];x=.73 if side==0 else 6.96
 # Original template body and panel heading only; preserve frames, master, logos.
 heading=next(s for s in sl.shapes if s.has_text_frame and abs(s.left/Inches(1)-x)<.02 and 1.45<s.top/Inches(1)<1.8)
 heading.text_frame.paragraphs[0].runs[0].text=title
 for s in list(sl.shapes):
  if s.has_text_frame and abs(s.left/Inches(1)-x)<.02 and 1.8<s.top/Inches(1)<2.0:s._element.getparent().remove(s._element)
 return sl,x

def bullets(sl,x,lines,y=2.0,size=17,h=4.5):box(sl,x,y,5.65,h,'\n'.join('• '+a for a in lines),size)
def stat(sl,x,y,value,label,w=1.8):
 box(sl,x,y,w,.55,value,29,TEAL,True);box(sl,x,y+.6,w,.65,label,12)
def bar(sl,x,y,label,value,maxv=40,suffix='%'):
 box(sl,x,y,4.9,.3,label,13)
 sh=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x+.06), Inches(y+.39), Inches(4.6*value/maxv), Inches(.22));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(TEAL);sh.line.fill.background()
 box(sl,x+4.7,y+.28,.8,.4,str(value)+suffix,16,BLUE,True)
def note(sl,x,text):box(sl,x,6.23,5.65,.48,text,10)
def steps(sl,x,items,y=2.05):
 for j,(a,b) in enumerate(items):
  yy=y+j*.84;box(sl,x,yy,.5,.5,str(j+1),22,TEAL,True);box(sl,x+.6,yy,5,.3,a,16,NAVY,True);box(sl,x+.6,yy+.33,5,.43,b,12)
def table(sl,x,y,rows,widths,size=13):
 for j,row in enumerate(rows):
  xx=x
  for value,w in zip(row,widths):box(sl,xx,y+j*.48,w,.46,str(value),size,NAVY if j==0 else INK,j==0, 'E3EEF2' if j==0 else None);xx+=w

# Avoid the template's top-left logo overlapping its title.
for sl in p.slides:
 for s in sl.shapes:
  if s.has_text_frame and s.top<Inches(.1) and s.width>Inches(10):s.left=Inches(1.48);s.width=Inches(9.8);[setattr(r.font,'size',Pt(21)) for a in s.text_frame.paragraphs for r in a.runs]
 for s in sl.shapes:
  if s.has_text_frame and 'Participant working template' in s.text:s.text=s.text.replace('  |  Participant working template','')

s,x=panel(0,0,'Team identity');box(s,x,2,5.6,.75,'TARANG',38,TEAL,True);box(s,x,2.85,5.6,.8,'See where your supply chain breaks\nbefore it does.',20,NAVY,True)
bullets(s,x,['Dead Programmers’ Society','Team ID: 743E7E','Sanjivani University'],4,18,2)
s,x=panel(0,1,'Track & challenge');bullets(s,x,['Track 3: Smart Operations &\nSustainable Supply Chain','TRACK-3-05: Disruption-aware logistics twin\nfor regional supply networks','Challenge 4: B2B operating model,\ndeployment and investment pitch'],2,18,3.5);box(s,x,5.25,5.5,.9,'Local stock → disruption test → recovery decision',18,TEAL,True)

s,x=panel(1,0,'Problem definition');box(s,x,2,5.6,1.0,'A nearby supplier is useful only if\nthe goods arrive before stock runs out.',22,NAVY,True);steps(s,x,[('Information is fragmented','Stock, availability and transport sit with different firms.'),('Disruptions change feasibility','Road closures, shortages, weather and cost changes.'),('Decisions are hard to compare','Which source + route meets demand at acceptable cost?')],3.25);note(s,x,'Kopargaon pilot context; local frequency and losses not yet measured.')
s,x=panel(1,1,'Users, buyer and payer');table(s,x,2,[['Participant','Job to be done'],['Retailer / buyer','Replenish stock'],['Supplier / producer','Offer ready goods'],['Warehouse','Store / transfer stock'],['Transporter','Provide routes + capacity']], [2.25,3.35],15);bullets(s,x,['Payer: regional buyer, distributor, FPO or carrier','Workaround to validate: calls + spreadsheets','Gap hypothesis: connect discovery, planning and action'],4.65,15,1.6)

s,x=panel(2,0,'Evidence: national MSME sample');stat(s,x,2,'2,097','MSMEs surveyed');stat(s,x+2.7,2,'19','sectors covered');bar(s,x,3.55,'Technology adoption',29);bar(s,x,4.35,'Inadequate infrastructure',19);bar(s,x,5.15,'Raw-material availability',17);note(s,x,'SIDBI / CRISIL, June 2025, pp. 21 & 101. Top-three challenges; not Kopargaon prevalence.')
s,x=panel(2,1,'SDG alignment & baseline');bullets(s,x,['SDG 9.3: participation in value chains','SDG 12.2: more efficient resource use','Measure: fulfilment, decision time and estimated freight CO₂e','Pilot baseline: collect during weeks 1–2','Trade-off: stock sharing can reveal competitive information','Response: selected-business access + human approval'],2,17,4.1);note(s,x,'UN targets: sdgs.un.org/goals/goal9 and /goal12. Operational proxies, not official SDG indicators.')

s,x=panel(3,0,'Solution concept');steps(s,x,[('List & choose an audience','Goods, quantities, locations; private or selected sharing.'),('Discover & connect','Find permitted stock; contact and chat with partners.'),('Stress-test the network','Model demand, fuel, weather, route and stock shocks.'),('Compare & act','Review cost, shortage and emissions; request stock.')]);note(s,x,'Simulations are previews; accepted requests reserve actual stock.')
s,x=panel(3,1,'Value proposition & alternatives');table(s,x,2,[['Existing approach','TARANG focus'],['Inventory tools','Cross-business recovery'],['Commerce networks','Disruption-aware planning'],['Enterprise twins','Small regional workflows'],['GPT with a file','Shared state + transactions']], [2.25,3.35],14);bullets(s,x,['User: identify feasible replenishment options','Sponsor: coordinate partners and improve fulfilment','Adoption: role dashboards + 4 interface languages'],4.7,16,1.5);note(s,x,'Not a claim of unique invention. Product references and limitations are in slide notes.')

s,x=panel(4,0,'Working prototype');box(s,x,2,5.5,.45,'Application: https://papor.in',20,TEAL,True);steps(s,x,[('Sign in as a business','Six roles; English, Hindi, Marathi and Urdu.'),('Find stock and simulate','Mapped businesses + directed transport network.'),('Send → accept → receive','Reservation and receipt tracked in SQLite.'),('Human review stays in control','Delivery and payment arranged between businesses.')],2.7)
s,x=panel(4,1,'Technology & operating design');bullets(s,x,['Browser UI + Python API + SQLite','Directed graph; daily inventory simulation','Bounded recovery candidates; explainable ranking','OpenStreetMap tiles; user-entered route data','Hashed passwords, sessions and ownership checks','Server-enforced stock audiences; private chat','No live AI model or verified road routing claimed'],2,16,4.2);note(s,x,'One good and receiver per run. Future: audited operations, integrations and stronger tenancy.')

s,x=panel(5,0,'Market sizing: bottom-up assumptions');stat(s,x,2,'Kopargaon','initial pilot geography',2.4);stat(s,x+2.9,2,'1 sponsor','proposed anchor customer',2.4);bullets(s,x,['TAM: count of eligible paying clusters × annual fee; national count not validated','SAM illustration: 100 clusters × ₹1.8L/year = ₹1.8 crore/year','SOM target: 20 Growth customers at year-end = ~₹36L exit ARR'],3.5,17,2.6);note(s,x,'Illustrative addressable scenarios and targets; not verified market size or signed customers.')
s,x=panel(5,1,'Pilot participant mix — proposed');[(bar(s,x,2+j*.7,label,value,10,'')) for j,(label,value) in enumerate([('Retailers / buyers',8),('Suppliers',5),('Producers',3),('Transporters',2),('Warehouses',2)])];box(s,x,5.65,5.6,.55,'0 verified customer interviews or paid commitments supplied.',14,BLUE,True);note(s,x,'Recruit through the sponsor. Validate stock-sharing comfort, usability and willingness to pay.')

s,x=panel(6,0,'Sponsor-led subscription model');table(s,x,2,[['Tier / month','Proposed scope'],['Participant: free','Within sponsored network'],['Starter: ₹4,999','Up to 25 active businesses'],['Growth: ₹14,999','Up to 100 active businesses'],['Enterprise: custom','Integrations + service levels']], [2.6,3],14);bullets(s,x,['Setup fee: ₹15k–₹40k; integrations scoped separately','Channels: FPOs, trade groups and logistics partners','Retention: fresh stock, useful requests, recovery reviews'],4.75,15,1.5);note(s,x,'Proposed packaging. Billing and organization-level administration are roadmap items.')
s,x=panel(6,1,'Onboarding, incentives & governance');steps(s,x,[('Verify → standardize → train','Business representative, shared SKU/unit, guided request.'),('Share selectively; gain useful demand','Partner-only quantities; fewer repetitive stock enquiries.'),('Support and escalation','Sponsor champion → TARANG support → incident owner.'),('Responsible operating boundary','Contracts, privacy terms and obligations reviewed pre-launch.')]);note(s,x,'10–15 implementation person-days assumed. No sale of confidential stock data; no payment custody.')

s,x=panel(7,0,'Lean launch cost model — assumptions');table(s,x,2,[['Setup allocation','₹ lakh'],['Product / prototype hardening','2.0'],['Onboarding & data preparation','1.0'],['Security & deployment readiness','1.0'],['Total one-time setup','4.0']], [4.2,1.3],15);bullets(s,x,['Fixed operating budget: ₹1 lakh / month','Variable service cost: ₹5,500 / Growth customer / month','Existing hardware; no IoT equipment required'],4.65,16,1.5);note(s,x,'Planning budget, not actual expenditure. Tax and custom integrations excluded.')
s,x=panel(7,1,'Growth customer: monthly economics');table(s,x,2,[['Revenue / cost','₹ / month'],['Subscription','14,999'],['Hosting / backups','1,500'],['Support / success','3,000'],['Other service costs','1,000'],['Contribution','9,499 (~63%)']], [3.9,1.6],14);box(s,x,5.15,5.6,.95,'CAC assumption ₹15k → ~1.6-month payback\n~11 Growth customers cover ₹1L fixed monthly cost',15,TEAL,True);note(s,x,'LTV not validated. 12-month contribution/customer ~₹1.14L; not a lifetime-value claim.')

s,x=panel(8,0,'12-month scenario — ₹ lakh');table(s,x,2,[['Quarter','Avg. paid','Revenue','Cost'],['Q1','0','0.00','7.00'],['Q2','2','0.90','3.33'],['Q3','6','2.70','3.99'],['Q4','12','5.40','4.98'],['Total','—','9.00','19.30']], [1.25,1.45,1.4,1.4],14);box(s,x,5.1,5.6,.9,'Net cash need: ~₹10.30L over 12 months\nOperating break-even: at 11 active Growth customers',16,TEAL,True);note(s,x,'No churn; timely collection; setup cost in Q1. Onboarding revenue excluded; month of break-even unproven.')
s,x=panel(8,1,'Funding request & financial safeguards');stat(s,x,2,'₹25 lakh','proposed milestone-based ask',3.5);bullets(s,x,['₹4L setup + ₹15.3L year-one operations','₹5.7L budget contingency / expansion capacity','If forecast collections arrive: ~₹14.7L closing cash','Sources sought: incubator, grant or seed investor','Risks: slow sales, support overload, delayed payment','Mitigation: staged hires, paid onboarding, milestone gates'],3.3,16,2.9);note(s,x,'Ask is a funding proposal, not investment secured. Forecast is scenario-based, not guaranteed.')

s,x=panel(9,0,'Execution roadmap');steps(s,x,[('Days 1–30 | product + field lead','Recruit sponsor; baseline interviews; prepare catalogue.'),('Days 31–60 | onboarding lead','Train 20 businesses; complete supervised requests.'),('Days 61–90 | customer success','Measure usage, data freshness and renewal intent.'),('Months 4–12 | sales + engineering','3 paid sponsors by month 6; target 20 by year-end.')]);note(s,x,'Targets subject to pilot evidence; partner commitments are not yet established.')
s,x=panel(9,1,'Deployment & scale');bullets(s,x,['Azure: isolated TARANG app behind HTTPS proxy','One authoritative DB for local + remote access','Backup and restore drills; patches and monitoring','Separate public demonstration from real business data','Scale gate: load tests → shared PostgreSQL + tenant isolation','Expand via sponsor networks in adjacent districts','Fallback: manual coordination if data or connectivity fails'],2,16,4.3);note(s,x,'Need: sponsor champion, data consent, onboarding support and secure production operations.')

s,x=panel(10,0,'Validation: evidence vs. targets');stat(s,x,2,'58','backend tests passed');stat(s,x+2.8,2,'4','JS test files passed');bullets(s,x,['Tested: stock conservation, capacity and disruption cases','Tested: account isolation, reservations and stock permissions','Comparator: same inputs, original routes vs. recovery','Not yet validated: browser usability, load, real-world savings','No local commercial baseline established'],3.5,16,2.4);note(s,x,'Local automated suite, 25 Oct 2026. Software correctness is not customer-impact validation.')
s,x=panel(10,1,'Risk register & impact measures');table(s,x,2,[['Risk | likelihood / impact','Response'],['Stale stock | high / high','Timestamp + update routines'],['Competitor access | med / high','Selected audience + consent'],['Adoption | high / high','Sponsor-led training'],['Service failure | med / high','Backups + human fallback']], [3.45,2.15],13);bullets(s,x,['Pilot targets: 90% listings refreshed within 24h','30% faster alternative-sourcing decisions vs. baseline','Weekly: fulfilment, stockouts and emergency spend','CO₂e estimates reported with factors and assumptions'],4.65,14,1.55);note(s,x,'Targets proposed, not achieved. SDG-linked operating metrics; no official indicator attribution.')

s,x=panel(11,0,'Investment pitch');box(s,x,2,5.6,1.25,'Help regional businesses turn a supply disruption into a feasible replenishment plan.',23,NAVY,True);bullets(s,x,['Why now: documented MSME availability and technology barriers','Proof: working multi-user simulator + request workflow','Advantage to build: trusted local network and usable data','12-month target: 20 paying sponsors; repeatable onboarding'],3.5,17,2.4);note(s,x,'Existing digital-twin and commerce systems are acknowledged; no monopoly or novelty claim.')
s,x=panel(11,1,'The ask');stat(s,x,2,'1 pilot sponsor','+ 20 participating businesses',4.5);box(s,x,3.3,5.6,.6,'₹25L milestone-based funding proposal',21,TEAL,True);bullets(s,x,['Partner receives: guided onboarding and measured pilot report','Support sought: domain mentor + consented operating data','Next step: sponsor discovery meeting and pilot agreement','Contact: team 743E7E • Sanjivani University','Demo: papor.in'],4.1,16,2.1);note(s,x,'See where your supply chain breaks before it does.')

sources={2:'SIDBI / CRISIL, Understanding Indian MSME Sector, June 2025, pp.21 and101. https://www.sidbi.in/uploads/publicationreport/Understanding-Indian-MSME-sector-Progress-and-Challenges%20-Unabridged-Version-07-07-2025.pdf\nUN SDG targets: https://sdgs.un.org/goals/goal9 and https://sdgs.un.org/goals/goal12',3:'Comparison of product positioning, not a claim of missing features in every competitor. Zoho: https://www.zoho.com/us/inventory/help/warehouses/warehouse-operations.html ; ONDC: https://www.ondc.org/pages/about-us.html ; anyLogistix: https://www.anylogistix.com/features/supply-chain-digital-twins/'}
for i,sl in enumerate(p.slides):
 sl.notes_slide.notes_text_frame.text=sources.get(i,'TARANG project implementation and proposed Challenge 4 operating model. Research, assumptions and future targets are distinguished in the slide. Financial values are illustrative; no customer revenue, adoption or field impact has been verified.')
output=Path(__file__).parent/'TARANG_Pragyan_Challenge4.pptx';p.save(output);print(output)
