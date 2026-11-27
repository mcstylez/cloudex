'use strict';
/* ================= Static game data ================= */

const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];

const NAMES = {
  en: {
    m: ['James','John','Robert','Michael','William','David','Joseph','Thomas','Daniel','Matthew','Anthony','Mark','Ethan','Noah','Liam','Mason','Lucas','Logan','Owen','Jack','Ryan','Tyler','Nathan','Caleb','Dylan'],
    f: ['Mary','Patricia','Jennifer','Linda','Elizabeth','Sarah','Jessica','Emily','Emma','Olivia','Ava','Sophia','Isabella','Mia','Charlotte','Amelia','Harper','Grace','Chloe','Lily','Hannah','Zoe','Madison','Abigail','Ella'],
    last: ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis','Wilson','Anderson','Taylor','Thomas','Moore','Jackson','Martin','Lee','Thompson','White','Harris','Clark','Lewis','Walker','Hall','Young','King','Wright','Scott','Green','Baker','Adams']
  },
  de: {
    m: ['Lukas','Leon','Finn','Jonas','Paul','Felix','Maximilian','Elias','Ben','Noah','Julian','Moritz'],
    f: ['Mia','Emma','Hannah','Sofia','Lea','Lena','Anna','Marie','Clara','Laura','Johanna','Greta'],
    last: ['Müller','Schmidt','Schneider','Fischer','Weber','Meyer','Wagner','Becker','Schulz','Hoffmann','Koch','Richter']
  },
  fr: {
    m: ['Lucas','Hugo','Louis','Gabriel','Arthur','Jules','Léo','Raphaël','Adam','Nathan','Théo','Paul'],
    f: ['Emma','Jade','Louise','Alice','Chloé','Lina','Léa','Manon','Camille','Inès','Juliette','Zoé'],
    last: ['Martin','Bernard','Dubois','Thomas','Robert','Richard','Petit','Durand','Leroy','Moreau','Simon','Laurent']
  },
  es: {
    m: ['Mateo','Santiago','Diego','Alejandro','Daniel','Pablo','Javier','Carlos','Miguel','Luis','Sebastián','Andrés'],
    f: ['Sofía','Valentina','Isabella','Camila','Lucía','María','Martina','Elena','Paula','Daniela','Carmen','Gabriela'],
    last: ['García','Rodríguez','González','Fernández','López','Martínez','Sánchez','Pérez','Gómez','Díaz','Hernández','Torres']
  },
  pt: {
    m: ['Miguel','Arthur','Davi','Gabriel','Pedro','Lucas','Rafael','Gustavo','Felipe','João','Bruno','Thiago'],
    f: ['Alice','Sophia','Helena','Valentina','Laura','Beatriz','Júlia','Manuela','Larissa','Ana','Mariana','Fernanda'],
    last: ['Silva','Santos','Oliveira','Souza','Lima','Pereira','Costa','Ferreira','Almeida','Ribeiro','Carvalho','Gomes']
  },
  it: {
    m: ['Leonardo','Francesco','Alessandro','Lorenzo','Mattia','Andrea','Gabriele','Riccardo','Tommaso','Marco','Luca','Giovanni'],
    f: ['Sofia','Giulia','Aurora','Alice','Ginevra','Emma','Giorgia','Beatrice','Chiara','Francesca','Elena','Martina'],
    last: ['Rossi','Russo','Ferrari','Esposito','Bianchi','Romano','Colombo','Ricci','Marino','Greco','Bruno','Gallo']
  },
  jp: {
    m: ['Haruto','Yuto','Sota','Riku','Hinata','Kaito','Ren','Takumi','Daiki','Kenji','Hiroshi','Yuki'],
    f: ['Yui','Hina','Sakura','Aoi','Yuna','Mei','Rin','Hana','Mio','Akari','Emi','Yuki'],
    last: ['Sato','Suzuki','Takahashi','Tanaka','Watanabe','Ito','Yamamoto','Nakamura','Kobayashi','Kato','Yoshida','Yamada']
  },
  in: {
    m: ['Aarav','Vihaan','Arjun','Rohan','Aditya','Rahul','Vikram','Karan','Sai','Ishaan','Dev','Ravi'],
    f: ['Aanya','Diya','Priya','Ananya','Isha','Kavya','Meera','Riya','Saanvi','Neha','Pooja','Asha'],
    last: ['Sharma','Patel','Singh','Kumar','Gupta','Reddy','Iyer','Nair','Mehta','Das','Joshi','Rao']
  }
};

const COUNTRIES = [
  { name: 'United States', flag: '🇺🇸', names: 'en', cities: ['New York','Los Angeles','Chicago','Houston','Phoenix','Seattle','Miami','Denver','Boston','Atlanta'] },
  { name: 'United Kingdom', flag: '🇬🇧', names: 'en', cities: ['London','Manchester','Birmingham','Leeds','Glasgow','Liverpool','Bristol'] },
  { name: 'Canada', flag: '🇨🇦', names: 'en', cities: ['Toronto','Vancouver','Montreal','Calgary','Ottawa'] },
  { name: 'Australia', flag: '🇦🇺', names: 'en', cities: ['Sydney','Melbourne','Brisbane','Perth','Adelaide'] },
  { name: 'Germany', flag: '🇩🇪', names: 'de', cities: ['Berlin','Hamburg','Munich','Cologne','Frankfurt'] },
  { name: 'France', flag: '🇫🇷', names: 'fr', cities: ['Paris','Marseille','Lyon','Toulouse','Nice'] },
  { name: 'Spain', flag: '🇪🇸', names: 'es', cities: ['Madrid','Barcelona','Valencia','Seville','Bilbao'] },
  { name: 'Mexico', flag: '🇲🇽', names: 'es', cities: ['Mexico City','Guadalajara','Monterrey','Puebla','Cancún'] },
  { name: 'Brazil', flag: '🇧🇷', names: 'pt', cities: ['São Paulo','Rio de Janeiro','Brasília','Salvador','Fortaleza'] },
  { name: 'Italy', flag: '🇮🇹', names: 'it', cities: ['Rome','Milan','Naples','Turin','Florence'] },
  { name: 'Japan', flag: '🇯🇵', names: 'jp', cities: ['Tokyo','Osaka','Kyoto','Yokohama','Sapporo'] },
  { name: 'India', flag: '🇮🇳', names: 'in', cities: ['Mumbai','Delhi','Bangalore','Chennai','Kolkata'] }
];

const PARENT_JOBS = ['Accountant','Teacher','Nurse','Mechanic','Electrician','Chef','Police Officer','Software Developer','Cashier','Plumber','Lawyer','Doctor','Truck Driver','Farmer','Architect','Dentist','Real Estate Agent','Firefighter','Pharmacist','Unemployed','Writer','Bartender','Engineer','Hairdresser','Janitor','Professor','Pilot','Barista'];
const RICH_JOBS = ['Lawyer','Doctor','Architect','Dentist','Software Developer','Engineer','Pilot','Pharmacist'];

/* Education levels: 0 none, 1 high school, 2 bachelor's, 3 graduate */
const EDU_NAMES = ['No education','High School','Bachelor\'s Degree','Graduate Degree'];
const MAJORS = ['Computer Science','Engineering','Business','Economics','Biology','Nursing','Psychology','English','History','Art','Music','Political Science'];
const UNI_TUITION = 22000;
const GRAD = {
  law: { name: 'Law School', degree: 'Law Degree (J.D.)', years: 3, smarts: 55, tuition: 45000 },
  med: { name: 'Medical School', degree: 'Medical Degree (M.D.)', years: 4, smarts: 70, tuition: 55000 },
  mba: { name: 'Business School', degree: 'MBA', years: 2, smarts: 45, tuition: 60000 }
};

const DEFAULT_CO = ['Acme Corp','Northwind','Bluebird Inc.','Vertex Group','Summit Co.','Pinnacle Ltd.'];
/* edu: min level; pt: available part-time to teens/students; grad: required graduate program; major: accepted majors */
const CAREERS = [
  { id:'fast', name:'Fast Food', edu:0, pt:true, minAge:14, titles:['Crew Member','Shift Leader','Assistant Manager','Restaurant Manager'], pay:[19000,25000,33000,47000], co:['Burger Barn','Taco Town','Fry Shack','Pizza Palace'] },
  { id:'retail', name:'Retail', edu:0, pt:true, minAge:14, titles:['Sales Associate','Senior Associate','Department Lead','Store Manager'], pay:[21000,26000,36000,55000], co:['MegaMart','Style Hub','GadgetWorld','HomeStop'] },
  { id:'lifeguard', name:'Recreation', edu:0, pt:true, minAge:15, minHealth:50, titles:['Lifeguard','Head Lifeguard','Aquatics Supervisor'], pay:[20000,26000,38000], co:['City Pool','Sunny Beach Club','AquaCenter'] },
  { id:'construction', name:'Construction', edu:0, minAge:18, minHealth:40, titles:['Laborer','Carpenter','Foreman','Site Manager'], pay:[32000,45000,62000,85000], co:['BuildRight','Ironclad Construction','Summit Builders'] },
  { id:'artist', name:'Visual Arts', edu:0, minAge:18, titles:['Street Artist','Gallery Artist','Renowned Artist'], pay:[12000,45000,180000], co:['Freelance','Canvas Collective'] },
  { id:'musician', name:'Music', edu:0, minAge:16, titles:['Busker','Session Musician','Touring Musician','Rock Star'], pay:[9000,40000,95000,1500000], co:['Freelance','Indie Records','Soundwave Music'] },
  { id:'actor', name:'Acting', edu:0, minAge:16, looks:60, titles:['Extra','Supporting Actor','Lead Actor','Movie Star'], pay:[15000,60000,250000,4000000], co:['Silver Screen Studios','Starlight Pictures'] },
  { id:'driver', name:'Transportation', edu:1, minAge:21, titles:['Delivery Driver','Truck Driver','Fleet Supervisor'], pay:[34000,52000,70000], co:['SwiftShip','Roadline Freight','QuickParcel'] },
  { id:'military', name:'Military', edu:1, minAge:18, minHealth:50, noRecord:true, titles:['Private','Sergeant','Lieutenant','Captain','General'], pay:[30000,42000,60000,90000,190000], co:['Armed Forces'] },
  { id:'police', name:'Law Enforcement', edu:1, minAge:21, minHealth:45, noRecord:true, titles:['Police Officer','Detective','Sergeant','Police Chief'], pay:[48000,65000,82000,130000], co:['City Police Department'] },
  { id:'fire', name:'Firefighting', edu:1, minAge:18, minHealth:60, titles:['Firefighter','Lieutenant','Captain','Fire Chief'], pay:[45000,60000,78000,120000], co:['City Fire Department'] },
  { id:'teacher', name:'Education', edu:2, titles:['Substitute Teacher','Teacher','Department Head','Principal'], pay:[35000,52000,64000,98000], co:['Lincoln High School','Maple Elementary','Riverside Academy'] },
  { id:'nurse', name:'Nursing', edu:2, major:['Nursing','Biology'], titles:['Nurse','Charge Nurse','Nurse Manager'], pay:[62000,78000,98000], co:['General Hospital','St. Mercy Hospital'] },
  { id:'software', name:'Software', edu:2, major:['Computer Science','Engineering'], titles:['Junior Developer','Software Engineer','Senior Engineer','Engineering Director','CTO'], pay:[70000,105000,145000,200000,320000], co:['Bytewise','Cloudnine Labs','Quantix','Pixelforge'] },
  { id:'finance', name:'Finance', edu:2, major:['Business','Economics'], titles:['Financial Analyst','Accountant','Senior Accountant','Finance Manager','CFO'], pay:[60000,75000,95000,140000,280000], co:['Goldleaf Capital','Ledger & Co.','Ironbank Partners'] },
  { id:'engineer', name:'Engineering', edu:2, major:['Engineering'], titles:['Junior Engineer','Engineer','Senior Engineer','Chief Engineer'], pay:[68000,90000,120000,170000], co:['Structura','Dynamo Works','Aerotech'] },
  { id:'psych', name:'Counseling', edu:2, major:['Psychology'], titles:['Counselor','Therapist','Clinical Director'], pay:[45000,72000,110000], co:['MindWell Clinic','Harbor Counseling'] },
  { id:'law', name:'Law', edu:3, grad:'law', titles:['Associate','Attorney','Senior Partner','Managing Partner'], pay:[90000,140000,250000,400000], co:['Hart & Lowell LLP','Sterling Legal','Brightman Law'] },
  { id:'med', name:'Medicine', edu:3, grad:'med', titles:['Resident','Physician','Surgeon','Chief of Surgery'], pay:[62000,210000,350000,500000], co:['General Hospital','St. Mercy Hospital','City Medical Center'] },
  { id:'exec', name:'Business Management', edu:3, grad:'mba', titles:['Management Trainee','Manager','Director','Vice President','CEO'], pay:[70000,110000,160000,260000,750000], co:['Omnicorp','Globex Holdings','Nimbus Enterprises'] }
];
const CAREER = Object.fromEntries(CAREERS.map(c => [c.id, c]));

const INTERVIEW_QS = [
  { q: 'Why do you want to work here?', a: ['I love what this company does.','I need the money, honestly.','My mom told me to apply.'] },
  { q: 'What is your greatest weakness?', a: ['I work too hard.','I struggle with public speaking, but I\'m improving.','Mornings. Definitely mornings.'] },
  { q: 'Where do you see yourself in five years?', a: ['In your chair.','Growing with this team.','On a beach somewhere.'] },
  { q: 'How do you handle conflict?', a: ['I listen first, then find common ground.','I avoid it at all costs.','I win.'] },
  { q: 'Tell me about yourself.', a: ['I\'m a hard worker who loves a challenge.','There\'s not much to tell.','*Tell your whole life story*'] }
];

const DISEASES = {
  'Common Cold':        { drain: 1,  cure: 0.95, cost: 100,   selfHeal: 0.8 },
  'Flu':                { drain: 3,  cure: 0.9,  cost: 300,   selfHeal: 0.6 },
  'Chickenpox':         { drain: 3,  cure: 0.9,  cost: 200,   selfHeal: 0.8, maxAge: 14 },
  'Migraines':          { drain: 1,  cure: 0.6,  cost: 500,   minAge: 12, selfHeal: 0.2 },
  'Depression':         { drain: 1,  cure: 0.5,  cost: 1500,  minAge: 13, happyDrain: 8, selfHeal: 0.2 },
  'Pneumonia':          { drain: 7,  cure: 0.85, cost: 3000,  selfHeal: 0.35, lethal: 0.02 },
  'High Blood Pressure':{ drain: 2,  cure: 0.5,  cost: 800,   minAge: 35 },
  'Diabetes':           { drain: 2,  cure: 0.2,  cost: 2000,  minAge: 30 },
  'Heart Disease':      { drain: 5,  cure: 0.35, cost: 20000, minAge: 45, lethal: 0.03 },
  'Cancer':             { drain: 8,  cure: 0.4,  cost: 50000, minAge: 30, lethal: 0.06, selfHeal: 0.05 },
  'Arthritis':          { drain: 1,  cure: 0.3,  cost: 1500,  minAge: 50 },
  'Dementia':           { drain: 3,  cure: 0.05, cost: 10000, minAge: 65, smartsDrain: 5 }
};

const HOUSE_TYPES = [
  { name: 'Studio Apartment', icon: '🏢', min: 80000, max: 180000 },
  { name: 'Condo', icon: '🏬', min: 150000, max: 350000 },
  { name: 'Farmhouse', icon: '🛖', min: 200000, max: 600000 },
  { name: 'Townhouse', icon: '🏘️', min: 250000, max: 500000 },
  { name: 'Suburban House', icon: '🏡', min: 300000, max: 750000 },
  { name: 'Beach House', icon: '🏖️', min: 800000, max: 2500000 },
  { name: 'Mansion', icon: '🏰', min: 2000000, max: 12000000 }
];
const CAR_BRANDS = ['Voltra','Kazumi','Ferrino','Brutus','Aurion','Nordvik','Cruzer','Solano'];
const CAR_TYPES = [
  { name: 'Used Hatchback', icon: '🚗', min: 3000, max: 8000 },
  { name: 'Compact Sedan', icon: '🚙', min: 18000, max: 26000 },
  { name: 'Pickup Truck', icon: '🛻', min: 30000, max: 55000 },
  { name: 'SUV', icon: '🚙', min: 35000, max: 60000 },
  { name: 'Electric Sedan', icon: '🔋', min: 40000, max: 90000 },
  { name: 'Sports Car', icon: '🏎️', min: 80000, max: 200000 },
  { name: 'Supercar', icon: '🏎️', min: 250000, max: 1000000 }
];

const PETS = [
  { species: 'Dog', icon: '🐕', cost: 300, life: [10, 15] },
  { species: 'Cat', icon: '🐈', cost: 150, life: [12, 18] },
  { species: 'Rabbit', icon: '🐇', cost: 80, life: [7, 10] },
  { species: 'Parrot', icon: '🦜', cost: 500, life: [20, 40] },
  { species: 'Hamster', icon: '🐹', cost: 30, life: [2, 3] },
  { species: 'Turtle', icon: '🐢', cost: 60, life: [30, 60] }
];
const PET_NAMES = ['Buddy','Luna','Max','Bella','Charlie','Coco','Milo','Daisy','Rocky','Pepper','Biscuit','Ziggy','Nugget','Shadow','Mochi','Peanut'];

const CRIMES = {
  shoplift:   { name: 'Shoplift', icon: '🛍️', min: 12, caught: 0.25, loot: [20, 300], years: [0, 1], verb: 'shoplifted some items' },
  pickpocket: { name: 'Pickpocket', icon: '👛', min: 14, caught: 0.3, loot: [10, 600], years: [0, 1], verb: 'picked a stranger\'s pocket' },
  burglary:   { name: 'Burglary', icon: '🏚️', min: 16, caught: 0.35, loot: [200, 8000], years: [1, 4], verb: 'burgled a house' },
  gta:        { name: 'Grand Theft Auto', icon: '🚘', min: 16, caught: 0.4, loot: [3000, 30000], years: [2, 6], verb: 'stole a car and sold it' },
  bank:       { name: 'Bank Robbery', icon: '🏦', min: 18, caught: 0.6, loot: [20000, 500000], years: [5, 20], verb: 'robbed a bank' }
};
