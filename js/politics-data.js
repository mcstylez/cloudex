'use strict';
/* ================= Political systems by country =================
   Party names are fictional but modelled on each country's political landscape.
   headMode: 'direct' (voters elect the leader) | 'parliament' (leader of the largest bloc) | 'party' (one-party state)
   elec: 'fptp' single-member districts | 'pr' party lists | 'mixed' half districts, half lists | 'mmp' districts + compensatory lists | 'tworound'
   regions: parallel to the country's cities (null = no elected regional office)
   parties: [name, short, ideology -100 (left) … 100 (right), colour, starting support %] */
const POL = {};
const pol = (c, o) => { POL[c] = Object.assign({ localTerm: 4, votingAge: 18, local: 'Mayor', council: 'City Council', threshold: 0, headLimit: 0, flags: [] }, o); };

pol('United States', { system: 'Federal presidential republic', head: 'President', headMode: 'direct', headTerm: 4, headLimit: 2, headMinAge: 35,
  legis: 'House of Representatives', member: 'Representative', district: 'Congressional District', seats: 435, term: 2, elec: 'fptp', minAge: 25,
  region: 'Governor', regions: ['New York','California','Illinois','Texas','Arizona','Washington','Florida','Colorado','Massachusetts','Georgia'],
  parties: [['Progressive Party','PRG',-35,'#2f6fde',47],['Liberty Party','LIB',45,'#d63c3c',46],['Green Alliance','GRN',-75,'#2fa36b',3],['Freedom Movement','FRM',75,'#e0b100',4]],
  note: 'Two big parties dominate. Presidents can serve at most two terms.' });
pol('Canada', { system: 'Federal parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'House of Commons', member: 'Member of Parliament', district: 'Riding', seats: 343, term: 4, elec: 'fptp', minAge: 18,
  region: 'Premier', regions: ['Ontario','British Columbia','Quebec','Alberta','Ontario','Alberta','Nova Scotia'],
  parties: [['Liberal Centre','LC',-15,'#d63c3c',36],['Conservative Union','CU',40,'#2f5fb5',36],['New Labour Democrats','NLD',-50,'#f08a24',15],['Bloc Régional','BR',-20,'#3bb3e0',7],['Green Canada','GC',-60,'#2fa36b',6]],
  note: 'The monarch is head of state; the Prime Minister runs the government.' });
pol('Mexico', { system: 'Federal presidential republic', head: 'President', headMode: 'direct', headTerm: 6, headLimit: 1, headMinAge: 35,
  legis: 'Chamber of Deputies', member: 'Federal Deputy', district: 'Electoral District', seats: 500, term: 3, elec: 'mixed', minAge: 21, localTerm: 3,
  region: 'Governor', regions: ['Mexico City','Jalisco','Nuevo León','Puebla','Quintana Roo','Baja California'],
  parties: [['Movimiento Renovación','MOR',-35,'#8b1e3f',52],['Acción Cívica','PAC',45,'#2f5fb5',20],['Partido Revolucionario','PRV',5,'#2fa36b',13],['Movimiento Naranja','MNA',-5,'#f08a24',11],['Verde Ecologista','PVE',0,'#7cc243',4]],
  note: 'Presidents serve a single six-year term, the sexenio.' });
pol('Brazil', { system: 'Federal presidential republic', head: 'President', headMode: 'direct', headTerm: 4, headLimit: 2, headMinAge: 35, twoRound: true,
  legis: 'Chamber of Deputies', member: 'Federal Deputy', district: 'State list', seats: 513, term: 4, elec: 'pr', minAge: 21, votingAge: 16, flags: ['compulsory'],
  region: 'Governor', regions: ['São Paulo','Rio de Janeiro','Federal District','Bahia','Ceará','Pernambuco'],
  parties: [['Partido dos Trabalhadores Unidos','PTU',-45,'#d63c3c',30],['Partido Liberal Nacional','PLN',55,'#1f5fa8',28],['Centrão Democrático','CDE',10,'#e0b100',24],['Socialismo e Liberdade','PSL',-75,'#8e44ad',9],['Novo Rumo','NR',60,'#f08a24',9]],
  note: 'Voting is compulsory from 18, optional from 16. Presidential elections go to a runoff if no one gets 50%.' });
pol('Argentina', { system: 'Federal presidential republic', head: 'President', headMode: 'direct', headTerm: 4, headLimit: 2, headMinAge: 30, twoRound: true,
  legis: 'Chamber of Deputies', member: 'National Deputy', district: 'Province list', seats: 257, term: 2, elec: 'pr', minAge: 25, votingAge: 16, flags: ['compulsory'],
  region: 'Governor', regions: ['Buenos Aires City','Córdoba','Santa Fe','Mendoza','Buenos Aires Province'],
  parties: [['Frente Justicialista','FJ',-30,'#4aa3df',34],['Libertad Radical','LR',70,'#7b3fa0',31],['Juntos por el Cambio','JC',25,'#e0b100',24],['Frente de Izquierda','FI',-85,'#c0392b',6],['Unión Federal','UF',5,'#2fa36b',5]],
  note: 'Voting is compulsory. Half the Chamber is renewed every two years.' });
pol('United Kingdom', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'House of Commons', member: 'Member of Parliament', district: 'Constituency', seats: 650, term: 5, elec: 'fptp', minAge: 18,
  region: 'Regional Mayor', regions: ['Greater London','Greater Manchester','West Midlands','West Yorkshire','Scotland','Liverpool City Region','West of England'],
  parties: [['People\'s Labour','LAB',-30,'#d63c3c',33],['Conservative & Unionist League','CON',35,'#2f5fb5',22],['Sovereignty Party','SOV',65,'#16a3a3',20],['Liberal Alliance','LIB',-5,'#f0a020',13],['Green Britain','GRN',-60,'#2fa36b',9],['Scottish Nationalists','SNP',-25,'#e8d33f',3]],
  note: 'First past the post often hands one party a big majority with well under half the vote.' });
pol('Ireland', { system: 'Parliamentary republic', head: 'Taoiseach', headMode: 'parliament',
  legis: 'Dáil Éireann', member: 'Teachta Dála (TD)', district: 'Dáil Constituency', seats: 174, term: 5, elec: 'pr', minAge: 21, localTerm: 5,
  region: null, regions: [],
  parties: [['Fianna Poblacht','FP',5,'#3fa34d',22],['Fine Náisiún','FN',15,'#2f6fde',21],['Sinn Éire','SE',-40,'#1f6b3a',23],['Social Democrats','SD',-45,'#8e44ad',7],['Irish Labour','LAB',-35,'#d63c3c',6],['Independents','IND',5,'#8a93a5',21]],
  note: 'Multi-seat constituencies use the single transferable vote. Independents are unusually strong.' });
pol('France', { system: 'Semi-presidential republic', head: 'President', headMode: 'direct', headTerm: 5, headLimit: 2, headMinAge: 18, twoRound: true,
  legis: 'Assemblée nationale', member: 'Député', district: 'Circonscription', seats: 577, term: 5, elec: 'tworound', minAge: 18, localTerm: 6,
  region: 'President of the Regional Council', regions: ['Île-de-France','Provence-Alpes-Côte d\'Azur','Auvergne-Rhône-Alpes','Occitanie','Provence-Alpes-Côte d\'Azur','Nouvelle-Aquitaine'],
  parties: [['Rassemblement Patriote','RP',65,'#1f3b80',31],['Front Populaire Uni','FPU',-55,'#d63c3c',28],['Renaissance Centriste','RC',15,'#f0b400',21],['Républicains Unis','RU',40,'#2f6fde',10],['Les Écologistes','ECO',-50,'#2fa36b',10]],
  note: 'The President is elected in two rounds and appoints a Prime Minister who needs the Assembly\'s support.' });
pol('Germany', { system: 'Federal parliamentary republic', head: 'Chancellor', headMode: 'parliament',
  legis: 'Bundestag', member: 'Member of the Bundestag', district: 'Wahlkreis', seats: 630, term: 4, elec: 'mmp', minAge: 18, threshold: 5, localTerm: 5,
  region: 'Minister-President', regions: ['Berlin','Hamburg','Bavaria','North Rhine-Westphalia','Hesse','Saxony'],
  parties: [['Christliche Union','CU',30,'#222222',29],['Alternative Partei','AP',70,'#3aa0d8',20],['Sozialdemokraten','SD',-25,'#d63c3c',16],['Die Grünen Bund','GB',-45,'#2fa36b',12],['Linke Liste','LL',-70,'#9b2b7a',9],['Freie Liberale','FL',35,'#f0d000',5],['Bündnis Sahra','BS',-30,'#7b3fa0',5]],
  note: 'You get two votes: one for your Wahlkreis MP and one for a party. Parties need 5% to enter the Bundestag.' });
pol('Netherlands', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Tweede Kamer', member: 'Member of the House', district: 'National list', seats: 150, term: 4, elec: 'pr', minAge: 18, threshold: 0.67, flags: ['appointedMayors'],
  region: null, regions: [],
  parties: [['Partij voor Vrijheid','PVV',70,'#1f3b80',22],['GroenLinks-Arbeid','GLA',-45,'#c0392b',17],['Volkspartij Liberaal','VVD',35,'#2f6fde',15],['Democraten 66','D66',-10,'#2fa36b',11],['Christen-Democratisch','CD',20,'#3d9a50',8],['Boer Burger Beweging','BBB',50,'#8bc34a',6],['Socialistische Partij','SP',-60,'#e53935',5],['Nieuw Contract','NC',10,'#283593',5],['Partij voor de Dieren','PvdD',-55,'#43a047',4],['Overige','OVR',0,'#8a93a5',7]],
  note: 'One national list with no districts, so even tiny parties win seats. Mayors are appointed by the Crown, not elected.' });
pol('Sweden', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Riksdag', member: 'Member of the Riksdag', district: 'Constituency list', seats: 349, term: 4, elec: 'pr', minAge: 18, threshold: 4,
  local: 'Municipal Council Chair', region: 'Regional Council Chair', regions: ['Stockholm County','Västra Götaland','Skåne','Uppsala County','Västerbotten'],
  parties: [['Arbetarnas Socialdemokrater','S',-25,'#d63c3c',33],['Svensk Tradition','ST',65,'#e0b100',20],['Moderata Samlingen','M',35,'#2f6fde',18],['Vänsterförbundet','V',-65,'#8b0000',8],['Centerpartiet Landsbygd','C',15,'#2e7d32',6],['Miljöpartiet','MP',-45,'#7cb342',5],['Kristdemokraterna','KD',40,'#1a237e',5],['Liberalerna','L',25,'#4fc3f7',5]],
  note: 'Seats are shared out proportionally; parties need 4% to get in.' });
pol('Spain', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Congreso de los Diputados', member: 'Diputado', district: 'Provincial list', seats: 350, term: 4, elec: 'pr', minAge: 18, threshold: 3,
  local: 'Alcalde (Mayor)', region: 'Regional President', regions: ['Comunidad de Madrid','Catalonia','Valencian Community','Andalusia','Basque Country','Andalusia'],
  parties: [['Partido Popular Español','PPE',30,'#2f6fde',33],['Socialista Obrero','PSO',-25,'#d63c3c',30],['Patria Unida','PU',70,'#5daa2b',13],['Sumar Izquierda','SI',-60,'#d81b60',9],['Junts Catalans','JC',20,'#1fb5ad',5],['Esquerra Republicana','ER',-35,'#f2b31a',5],['Nacionalistas Vascos','NV',15,'#2e7d32',5]],
  note: 'Each province elects a list of deputies. Regional parties often decide who governs.' });
pol('Italy', { system: 'Parliamentary republic', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Camera dei Deputati', member: 'Deputato', district: 'Collegio', seats: 400, term: 5, elec: 'mixed', minAge: 25, threshold: 3, localTerm: 5,
  local: 'Sindaco (Mayor)', region: 'Regional President', regions: ['Lazio','Lombardy','Campania','Piedmont','Tuscany','Emilia-Romagna'],
  parties: [['Fratelli della Patria','FP',60,'#1f3b80',28],['Partito Democratico Unito','PDU',-30,'#d63c3c',23],['Movimento Civico','MC',-10,'#f0c419',12],['Lega Federale','LF',65,'#2e8b3e',9],['Forza Liberale','FL',35,'#4aa3df',9],['Alleanza Verde Sinistra','AVS',-65,'#5c9c35',7],['Azione Centro','AC',10,'#1565c0',4],['Altri','ALT',0,'#8a93a5',8]],
  note: 'Governments are often coalitions, and they rarely last a full term.' });
pol('Poland', { system: 'Parliamentary republic with an elected President', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Sejm', member: 'Poseł (MP)', district: 'Electoral District list', seats: 460, term: 4, elec: 'pr', minAge: 21, threshold: 5, localTerm: 5,
  local: 'Prezydent Miasta (Mayor)', region: 'Voivodeship Marshal', regions: ['Masovian','Lesser Poland','Łódź','Lower Silesian','Pomeranian','Greater Poland'],
  parties: [['Prawo i Naród','PiN',55,'#1f3b80',33],['Koalicja Obywatelska Nowa','KON',5,'#f08a24',31],['Konfederacja Wolności','KW',75,'#14213d',12],['Trzecia Droga','TD',15,'#f0c419',12],['Lewica Razem','LR',-55,'#d63c3c',9],['Inni','INN',0,'#8a93a5',3]],
  note: 'Parties need 5% (coalitions 8%) to enter the Sejm.' });
pol('Russia', { system: 'Federal semi-presidential republic (dominant party)', head: 'President', headMode: 'direct', headTerm: 6, headLimit: 2, headMinAge: 35,
  legis: 'State Duma', member: 'Duma Deputy', district: 'Single-mandate district', seats: 450, term: 5, elec: 'mixed', minAge: 21, threshold: 5, flags: ['dominant'],
  region: 'Governor', regions: ['Moscow','Saint Petersburg','Novosibirsk Oblast','Tatarstan','Sverdlovsk Oblast'],
  parties: [['United Russia Front','URF',40,'#2f5fb5',62],['Communist Workers\' Party','CWP',-60,'#c0392b',13],['Liberal Democratic Nationalists','LDN',60,'#f0c419',8],['Fair Russia Socialists','FRS',-30,'#f08a24',7],['New People','NP',20,'#26c6da',6],['Democratic Choice','DC',-5,'#8a93a5',4]],
  note: 'Elections are held, but the ruling party dominates. Opposition politicians face raids, arrests and pressure.' });
pol('Turkey', { system: 'Presidential republic', head: 'President', headMode: 'direct', headTerm: 5, headLimit: 2, headMinAge: 40, twoRound: true,
  legis: 'Grand National Assembly', member: 'Member of Parliament', district: 'Province list', seats: 600, term: 5, elec: 'pr', minAge: 18, threshold: 7, localTerm: 5,
  local: 'Metropolitan Mayor', region: null, regions: [], flags: ['pressure'],
  parties: [['Justice & Development Union','JDU',45,'#f08a24',36],['Republican People\'s Movement','RPM',-20,'#d63c3c',32],['Nationalist Action','NA',70,'#8b0000',9],['Peoples\' Equality','PE',-55,'#8e44ad',9],['Good Party','GP',40,'#4aa3df',8],['New Welfare','NW',55,'#2e7d32',6]],
  note: 'The President leads the government directly. Provincial governors are appointed, but big-city mayors are elected and powerful.' });
pol('Egypt', { system: 'Presidential republic (dominant party)', head: 'President', headMode: 'direct', headTerm: 6, headLimit: 2, headMinAge: 40,
  legis: 'House of Representatives', member: 'Member of Parliament', district: 'Electoral district', seats: 596, term: 5, elec: 'mixed', minAge: 25, flags: ['dominant', 'compulsory'],
  local: 'Local Council Head', region: null, regions: [],
  parties: [['Nation\'s Future','NF',35,'#2f5fb5',55],['Homeland Defenders','HD',40,'#2e7d32',14],['Republican People','RP',30,'#d63c3c',10],['Social Democrats of Egypt','SDE',-30,'#f08a24',8],['Wafd Liberals','WL',15,'#43a047',7],['Independents','IND',10,'#8a93a5',6]],
  note: 'Governors are appointed by the President. The ruling coalition dominates parliament.' });
pol('Nigeria', { system: 'Federal presidential republic', head: 'President', headMode: 'direct', headTerm: 4, headLimit: 2, headMinAge: 35,
  legis: 'House of Representatives', member: 'Member of the House', district: 'Federal Constituency', seats: 360, term: 4, elec: 'fptp', minAge: 25,
  local: 'Local Government Chairman', region: 'Governor', regions: ['Lagos State','Federal Capital Territory','Kano State','Oyo State','Rivers State','Enugu State'],
  parties: [['All Progressives Alliance','APA',25,'#2f6fde',40],['Peoples Democratic Congress','PDC',10,'#d63c3c',30],['Labour Front','LF',-30,'#2e7d32',19],['New Nigeria People\'s','NNP',5,'#c62828',8],['Others','OTH',0,'#8a93a5',3]],
  note: 'To win the presidency you need the most votes and at least 25% in two-thirds of states.' });
pol('South Africa', { system: 'Parliamentary republic', head: 'President', headMode: 'parliament',
  legis: 'National Assembly', member: 'Member of Parliament', district: 'Provincial list', seats: 400, term: 5, elec: 'pr', minAge: 18, localTerm: 5,
  region: 'Premier', regions: ['Gauteng','Western Cape','KwaZulu-Natal','Gauteng','Eastern Cape'],
  parties: [['Liberation Congress','LC',-25,'#2e7d32',40],['Democratic Alliance SA','DA',25,'#1e63c4',22],['uMkhonto Nation','MKN',-30,'#1b5e20',14],['Economic Freedom Fighters','EFF',-70,'#c62828',10],['Inkatha Freedom','IF',20,'#e53935',4],['Patriotic Alliance','PA',30,'#2e7d32',3],['Others','OTH',0,'#8a93a5',7]],
  note: 'Parliament elects the President, who runs the government. Seats are fully proportional with no threshold.' });
pol('India', { system: 'Federal parliamentary republic', head: 'Prime Minister', headMode: 'parliament',
  legis: 'Lok Sabha', member: 'Member of Parliament', district: 'Lok Sabha Constituency', seats: 543, term: 5, elec: 'fptp', minAge: 25, localTerm: 5,
  region: 'Chief Minister', regions: ['Maharashtra','Delhi','Karnataka','Tamil Nadu','West Bengal','Telangana'],
  parties: [['Bharatiya Rashtriya Party','BRP',45,'#f08a24',37],['National Congress Party','NCP',-15,'#4aa3df',22],['Samajwadi Socialists','SS',-30,'#d63c3c',5],['Trinamool Bengal','TB',-20,'#2e7d32',4],['Dravida Progressive','DP',-25,'#212121',3],['Aam Janata Party','AJP',-10,'#1565c0',3],['Regional Parties','REG',0,'#8a93a5',26]],
  note: 'The world\'s largest election, held in phases over several weeks.' });
pol('China', { system: 'One-party socialist republic', head: 'General Secretary', headMode: 'party',
  legis: 'National People\'s Congress', member: 'NPC Deputy', district: 'Provincial delegation', seats: 2977, term: 5, elec: 'none', minAge: 18,
  local: 'Mayor', region: 'Provincial Party Secretary', regions: ['Beijing','Shanghai','Guangdong','Guangdong','Sichuan','Hubei'], flags: ['oneparty'],
  parties: [['Communist Party','CPC',-20,'#d32f2f',94],['Revolutionary Committee','RC',-10,'#8b0000',2],['Democratic League','DL',-5,'#1565c0',2],['Zhi Gong Party','ZG',0,'#8a93a5',2]],
  note: 'The Communist Party holds all real power. Careers are built by rising through party ranks, not by winning elections.' });
pol('Japan', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'House of Representatives', member: 'Member of the Diet', district: 'Single-member district', seats: 465, term: 4, elec: 'mixed', minAge: 25,
  local: 'Mayor', region: 'Governor', regions: ['Tokyo','Osaka','Kyoto','Kanagawa','Hokkaido','Fukuoka'],
  parties: [['Liberal Democratic Union','LDU',40,'#2e7d32',33],['Constitutional Democrats','CD',-20,'#1565c0',20],['Democratic Party for the People','DPP',10,'#f0c419',11],['Innovation Party','IP',30,'#8bc34a',9],['Clean Government Party','CGP',10,'#e91e63',8],['Japanese Communist Party','JCP',-70,'#d32f2f',5],['Sanseito','SAN',65,'#ff8f00',6],['Reiwa Shinsengumi','RS',-50,'#e040fb',8]],
  note: 'One party has governed for most of the post-war era. The Emperor is a symbol of the state with no political power.' });
pol('South Korea', { system: 'Presidential republic', head: 'President', headMode: 'direct', headTerm: 5, headLimit: 1, headMinAge: 40,
  legis: 'National Assembly', member: 'Member of the National Assembly', district: 'Constituency', seats: 300, term: 4, elec: 'mixed', minAge: 18,
  local: 'Mayor', region: null, regions: [],
  parties: [['Democratic Alliance','DA',-25,'#1565c0',45],['People Power Union','PPU',40,'#d32f2f',38],['Rebuilding Korea','RK',-40,'#283593',8],['Reform Party','RP',30,'#f08a24',5],['Justice Labor','JL',-65,'#f0c419',4]],
  note: 'Presidents serve one five-year term with no re-election.' });
pol('Philippines', { system: 'Presidential republic', head: 'President', headMode: 'direct', headTerm: 6, headLimit: 1, headMinAge: 40,
  legis: 'House of Representatives', member: 'District Representative', district: 'Legislative District', seats: 316, term: 3, elec: 'fptp', minAge: 25, localTerm: 3,
  region: 'Governor', regions: ['Metro Manila','Metro Manila','Cebu','Davao del Sur','Benguet'],
  parties: [['Federal Party','FP',30,'#2e7d32',26],['Lakas Christian Democrats','LCD',20,'#1565c0',25],['Nacionalista Party','NP',25,'#d32f2f',17],['Liberal Party','LP',-15,'#f0c419',16],['Akbayan Citizens','AC',-50,'#7b1fa2',8],['National Unity','NU',15,'#26a69a',8]],
  note: 'Political dynasties are common, and fame helps a lot. Presidents serve a single six-year term.' });
pol('Australia', { system: 'Federal parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'House of Representatives', member: 'Member of Parliament', district: 'Electorate', seats: 150, term: 3, elec: 'fptp', minAge: 18, flags: ['compulsory', 'sausage'],
  local: 'Lord Mayor', region: 'Premier', regions: ['New South Wales','Victoria','Queensland','Western Australia','South Australia','Tasmania'],
  parties: [['Australian Labor','ALP',-25,'#d32f2f',35],['Liberal–National Coalition','LNC',35,'#1565c0',33],['Greens Australia','GRN',-60,'#2e7d32',12],['One Nation League','ONL',70,'#f08a24',8],['Teal Independents','TI',0,'#00897b',7],['Others','OTH',0,'#8a93a5',5]],
  note: 'Voting is compulsory and uses ranked preferences. Polling booths famously sell "democracy sausages".' });
pol('New Zealand', { system: 'Parliamentary democracy & constitutional monarchy', head: 'Prime Minister', headMode: 'parliament',
  legis: 'House of Representatives', member: 'Member of Parliament', district: 'Electorate', seats: 120, term: 3, elec: 'mmp', minAge: 18, threshold: 5, localTerm: 3,
  region: null, regions: [],
  parties: [['National Party','NAT',35,'#1565c0',33],['NZ Labour','LAB',-25,'#d32f2f',29],['Green Party Aotearoa','GRN',-55,'#2e7d32',11],['ACT Liberty','ACT',60,'#f0c419',9],['NZ First','NZF',40,'#212121',8],['Māori Party','TPM',-40,'#8d6e63',4],['Others','OTH',0,'#8a93a5',6]],
  note: 'MMP: two votes, one for your electorate MP and one for a party. Parties need 5% or one electorate seat.' });

/* Issues that laws can change. Each option: [label, ideology lean]. The first option is index 0. */
const ISSUES = {
  tax:         { name: 'Income Tax', icon: '💰', opts: [['Cut income tax', 25], ['Raise income tax', -25]], effect: ['Take-home pay rises to 80%', 'Take-home pay falls to 68%'] },
  health:      { name: 'Healthcare', icon: '🏥', opts: [['Universal public healthcare', -30], ['Privatize healthcare', 30]], effect: ['Doctor visits cost 75% less', 'Doctor visits cost 30% more'] },
  tuition:     { name: 'University Tuition', icon: '🎓', opts: [['Make university free', -30], ['Raise tuition fees', 25]], effect: ['University is free', 'Tuition is 30% higher'] },
  wage:        { name: 'Minimum Wage', icon: '🧾', opts: [['Raise the minimum wage', -25], ['Abolish the minimum wage', 40]], effect: ['Entry-level pay +15%', 'Entry-level pay -10%'] },
  cannabis:    { name: 'Cannabis', icon: '🌿', opts: [['Legalize cannabis', -20], ['Crack down on drugs', 30]], effect: ['Drug dealing is less risky, less profitable', 'Drug dealing is riskier'] },
  police:      { name: 'Policing', icon: '🚓', opts: [['Increase police funding', 30], ['Cut police funding', -35]], effect: ['Criminals are caught more often', 'Criminals are caught less often'] },
  climate:     { name: 'Climate', icon: '🌍', opts: [['Carbon tax & renewables', -30], ['Expand oil & gas', 35]], effect: ['Cleaner air: small health boost each year', 'Cheaper energy: small yearly cash bonus'] },
  housing:     { name: 'Housing', icon: '🏘️', opts: [['Build public housing', -25], ['Deregulate construction', 25]], effect: ['Homes 10% cheaper', 'Homes 5% cheaper, values grow faster'] },
  immigration: { name: 'Immigration', icon: '🛂', opts: [['Open up immigration', -35], ['Restrict immigration', 40]], effect: ['More workers, faster growth', 'Fewer workers'] },
  pensions:    { name: 'Pensions', icon: '👵', opts: [['Increase state pensions', -20], ['Raise the retirement age', 30]], effect: ['Pensions +25%', 'Pensions -15%'] }
};
const LOCAL_ISSUES = [
  ['Fix potholes', 0, '🕳️'], ['Build bike lanes', -20, '🚲'], ['Expand public transit', -15, '🚇'], ['Hire more police', 25, '👮'],
  ['Open a new park', -10, '🌳'], ['Cut local taxes', 25, '💸'], ['Build affordable housing', -20, '🏢'], ['Host a city festival', 0, '🎪'],
  ['Ban cars downtown', -40, '🚫'], ['Approve a new stadium', 15, '🏟️']
];
const CHINA_RANKS = ['Party Member', 'Village Official', 'County Party Secretary', 'City Mayor', 'Provincial Governor', 'Politburo Member', 'Politburo Standing Committee', 'General Secretary'];
const PARTY_COLORS = ['#e65100', '#6a1b9a', '#00838f', '#ad1457', '#558b2f', '#4527a0', '#c62828', '#283593', '#f9a825', '#37474f'];
