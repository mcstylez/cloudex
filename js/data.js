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
  },
  nl: { m: ['Daan','Sem','Lucas','Levi','Finn','Milan','Thijs','Jesse','Bram','Ruben','Lars','Sven'], f: ['Emma','Julia','Tess','Sophie','Zoë','Mila','Sara','Eva','Lotte','Fleur','Noor','Anouk'], last: ['de Jong','Jansen','de Vries','van den Berg','van Dijk','Bakker','Visser','Smit','Meijer','de Boer','Mulder','Bos'] },
  sv: { m: ['William','Liam','Noah','Hugo','Oscar','Lucas','Elias','Axel','Erik','Nils','Olle','Gustav'], f: ['Alice','Maja','Elsa','Astrid','Wilma','Freja','Ebba','Saga','Alva','Ella','Linnea','Ingrid'], last: ['Andersson','Johansson','Karlsson','Nilsson','Eriksson','Larsson','Olsson','Persson','Svensson','Gustafsson','Lindberg','Berg'] },
  pl: { m: ['Jakub','Antoni','Jan','Szymon','Filip','Kacper','Mateusz','Piotr','Tomasz','Michał','Wojciech','Kamil'], f: ['Zuzanna','Julia','Zofia','Hanna','Maja','Lena','Alicja','Natalia','Oliwia','Agnieszka','Katarzyna','Magdalena'], last: ['Nowak','Kowalczyk','Wójcik','Woźniak','Mazur','Krawczyk','Kaczmarek','Zając','Król','Wieczorek','Jabłoński','Pawlak'] },
  ru: { m: ['Alexander','Dmitri','Maxim','Ivan','Mikhail','Artyom','Sergei','Nikolai','Andrei','Pavel','Yuri','Boris'], f: ['Anastasia','Maria','Sofia','Anna','Daria','Polina','Ekaterina','Olga','Natalia','Irina','Tatiana','Svetlana'], last: ['Ivanov','Smirnov','Kuznetsov','Popov','Vasiliev','Petrov','Sokolov','Mikhailov','Novikov','Fedorov','Morozov','Volkov'] },
  tr: { m: ['Yusuf','Eymen','Ömer','Mustafa','Ahmet','Emir','Kerem','Can','Mehmet','Burak','Emre','Murat'], f: ['Zeynep','Elif','Defne','Eylül','Asel','Azra','Ayşe','Fatma','Merve','Ebru','Selin','Deniz'], last: ['Yılmaz','Kaya','Demir','Şahin','Çelik','Yıldız','Yıldırım','Öztürk','Aydın','Özdemir','Arslan','Doğan'] },
  ar: { m: ['Mohamed','Ahmed','Omar','Youssef','Mahmoud','Mostafa','Karim','Ali','Hassan','Tarek','Amr','Khaled'], f: ['Fatma','Nour','Mariam','Salma','Habiba','Aya','Yasmin','Farida','Hana','Layla','Dina','Mona'], last: ['Hassan','Ibrahim','Mahmoud','Ali','Abdelrahman','Saleh','Fathy','Mostafa','Youssef','Gamal','Nasser','Farouk'] },
  ng: { m: ['Chinedu','Emeka','Oluwaseun','Tunde','Ibrahim','Chukwuma','Femi','Obinna','Musa','Ayodele','Kelechi','Babatunde'], f: ['Ngozi','Chiamaka','Funmilayo','Aisha','Adaeze','Folake','Amaka','Zainab','Yewande','Ifeoma','Blessing','Temitope'], last: ['Okafor','Adeyemi','Okonkwo','Bello','Eze','Olawale','Nwosu','Abubakar','Adebayo','Obi','Ogunleye','Chukwu'] },
  za: { m: ['Thabo','Sipho','Lwazi','Johan','Pieter','Bongani','Kagiso','Themba','Ruan','Mandla','Lethabo','Jason'], f: ['Lerato','Naledi','Zanele','Ayanda','Annelie','Precious','Nomsa','Thandi','Mia','Palesa','Karabo','Chloe'], last: ['Nkosi','Dlamini','Ndlovu','van der Merwe','Botha','Mokoena','Khumalo','Naidoo','Pillay','Mahlangu','Zulu','Smith'] },
  zh: { m: ['Wei','Hao','Jun','Lei','Yang','Ming','Jie','Tao','Chen','Bo','Zhi','Long'], f: ['Fang','Li','Mei','Xin','Yan','Ying','Jing','Hui','Lan','Na','Xiu','Yu'], last: ['Wang','Li','Zhang','Liu','Chen','Yang','Huang','Zhao','Wu','Zhou','Xu','Sun'] },
  ko: { m: ['Min-jun','Seo-jun','Do-yun','Ji-ho','Ha-jun','Joon-young','Hyun-woo','Sung-min','Tae-yang','Jae-won','Dong-hyun','Woo-jin'], f: ['Seo-yeon','Ji-woo','Ha-eun','Min-seo','Su-ah','Ji-yoo','Yuna','Eun-ji','Hye-jin','So-yeon','Da-eun','Ye-jin'], last: ['Kim','Lee','Park','Choi','Jung','Kang','Cho','Yoon','Jang','Lim','Han','Shin'] },
  ph: { m: ['Jose','Juan','Mark','Miguel','Angelo','Christian','Rafael','Carlo','Paolo','Jericho','Nathaniel','Jomar'], f: ['Maria','Angel','Princess','Kristine','Andrea','Nicole','Bea','Jasmine','Patricia','Camille','Joanna','Mae'], last: ['Santos','Reyes','Cruz','Bautista','Ocampo','Garcia','Mendoza','Torres','Tomas','Andrada','Castillo','Villanueva'] },
  ga: { m: ['Seán','Conor','Jack','Cian','Oisín','Darragh','Liam','Patrick','Fionn','Ciarán','Rory','Eoin'], f: ['Aoife','Saoirse','Niamh','Ciara','Siobhán','Róisín','Emma','Grace','Orla','Caoimhe','Clodagh','Sinéad'], last: ['Murphy','Kelly','O\'Sullivan','Walsh','O\'Brien','Byrne','Ryan','O\'Connor','O\'Neill','Doyle','McCarthy','Kavanagh'] }
};

/* Each country has its own school system:
   stages: [startAge, name], exams: national exams (age taken, name, grading scale),
   unis: best → easiest, tuition: university cost per year, tags: country-specific school life events */
const C = (name, flag, names, look, cities, school) => ({ name, flag, names, look, cities, school });
const COUNTRIES = [
  C('United States','🇺🇸','en','mixed',['New York','Los Angeles','Chicago','Houston','Phoenix','Seattle','Miami','Denver','Boston','Atlanta'],
    { stages: [[5,'Elementary School'],[11,'Middle School'],[14,'High School']], exams: [{ age: 17, name: 'SAT', scale: 'sat' }], diploma: 'High School Diploma', tuition: 35000,
      unis: ['Harvard University','Stanford University','University of Michigan','Ohio State University','Arizona State University','Riverside Community College'], tags: ['prom','spelling'] }),
  C('Canada','🇨🇦','en','mixed',['Toronto','Vancouver','Montreal','Calgary','Ottawa','Edmonton','Halifax'],
    { stages: [[5,'Elementary School'],[12,'Junior High'],[15,'High School']], exams: [{ age: 17, name: 'Provincial Exams', scale: 'pct' }], diploma: 'High School Diploma', tuition: 7000,
      unis: ['University of Toronto','McGill University','University of British Columbia','McMaster University','University of Calgary','Humber College'], tags: ['prom'] }),
  C('Mexico','🇲🇽','es','latam',['Mexico City','Guadalajara','Monterrey','Puebla','Cancún','Tijuana'],
    { stages: [[6,'Primaria'],[12,'Secundaria'],[15,'Preparatoria']], exams: [{ age: 17, name: 'EXANI-II', scale: 'exani' }], diploma: 'Bachillerato Certificate', tuition: 1500,
      unis: ['UNAM','Tecnológico de Monterrey','Instituto Politécnico Nacional','Universidad de Guadalajara','BUAP','Universidad Tecnológica'], tags: ['quince','uniform'] }),
  C('Brazil','🇧🇷','pt','latam',['São Paulo','Rio de Janeiro','Brasília','Salvador','Fortaleza','Recife'],
    { stages: [[6,'Ensino Fundamental I'],[11,'Ensino Fundamental II'],[15,'Ensino Médio']], exams: [{ age: 17, name: 'ENEM', scale: 'enem' }], diploma: 'Ensino Médio Certificate', tuition: 1000,
      unis: ['Universidade de São Paulo','UNICAMP','UFRJ','UFMG','PUC-Rio','Faculdade Estácio'], tags: ['carnival','uniform'] }),
  C('Argentina','🇦🇷','es','south_euro',['Buenos Aires','Córdoba','Rosario','Mendoza','La Plata'],
    { stages: [[6,'Escuela Primaria'],[12,'Escuela Secundaria']], exams: [{ age: 17, name: 'Final Exams', scale: 'ten' }], diploma: 'Bachiller Diploma', tuition: 500,
      unis: ['Universidad de Buenos Aires','Universidad de San Andrés','Universidad Nacional de Córdoba','Universidad Nacional de La Plata','Universidad Nacional de Rosario','Instituto Terciario'], tags: ['quince'] }),
  C('United Kingdom','🇬🇧','en','mixed',['London','Manchester','Birmingham','Leeds','Glasgow','Liverpool','Bristol'],
    { stages: [[4,'Primary School'],[11,'Secondary School'],[16,'Sixth Form']], exams: [{ age: 16, name: 'GCSEs', scale: 'gcse' }, { age: 17, name: 'A-Levels', scale: 'alevel' }], diploma: 'A-Levels', tuition: 9250,
      unis: ['University of Oxford','University of Cambridge','Imperial College London','University of Edinburgh','University of Leeds','Bournemouth University'], tags: ['uniform','sportsday'] }),
  C('Ireland','🇮🇪','ga','west',['Dublin','Cork','Galway','Limerick','Waterford'],
    { stages: [[4,'Primary School'],[12,'Secondary School']], exams: [{ age: 15, name: 'Junior Cycle', scale: 'pct' }, { age: 17, name: 'Leaving Cert', scale: 'leaving' }], diploma: 'Leaving Certificate', tuition: 3000,
      unis: ['Trinity College Dublin','University College Dublin','University College Cork','University of Galway','Maynooth University','Dundalk Institute of Technology'], tags: ['uniform','transition'] }),
  C('France','🇫🇷','fr','west',['Paris','Marseille','Lyon','Toulouse','Nice','Bordeaux'],
    { stages: [[6,'École Primaire'],[11,'Collège'],[15,'Lycée']], exams: [{ age: 15, name: 'Brevet', scale: 'bac' }, { age: 17, name: 'Baccalauréat', scale: 'bac' }], diploma: 'Baccalauréat', tuition: 200,
      unis: ['École Polytechnique','Sciences Po','Sorbonne Université','Université de Lyon','Université de Bordeaux','Université de Perpignan'], tags: ['strike'] }),
  C('Germany','🇩🇪','de','west',['Berlin','Hamburg','Munich','Cologne','Frankfurt','Leipzig'],
    { stages: [[6,'Grundschule'],[10,'Gymnasium']], exams: [{ age: 17, name: 'Abitur', scale: 'abitur' }], diploma: 'Abitur', tuition: 300,
      unis: ['LMU Munich','Heidelberg University','Technical University of Munich','Humboldt University of Berlin','University of Cologne','Hochschule Bremen'], tags: ['schultuete'] }),
  C('Netherlands','🇳🇱','nl','west',['Amsterdam','Rotterdam','The Hague','Utrecht','Eindhoven','Groningen'],
    { stages: [[4,'Basisschool'],[12,'VWO']], exams: [{ age: 11, name: 'Doorstroomtoets', scale: 'pct' }, { age: 17, name: 'Eindexamen', scale: 'dutch' }], diploma: 'VWO Diploma', tuition: 2500,
      unis: ['Delft University of Technology','University of Amsterdam','Leiden University','Utrecht University','Erasmus University Rotterdam','Hogeschool Rotterdam'], tags: ['bike'] }),
  C('Sweden','🇸🇪','sv','nordic',['Stockholm','Gothenburg','Malmö','Uppsala','Umeå'],
    { stages: [[6,'Förskoleklass'],[7,'Grundskola'],[16,'Gymnasium']], exams: [{ age: 17, name: 'Final Grades', scale: 'merit' }], diploma: 'Gymnasieexamen', tuition: 100,
      unis: ['Karolinska Institute','KTH Royal Institute of Technology','Lund University','Uppsala University','Stockholm University','Mid Sweden University'], tags: ['studenten'] }),
  C('Spain','🇪🇸','es','south_euro',['Madrid','Barcelona','Valencia','Seville','Bilbao','Málaga'],
    { stages: [[6,'Educación Primaria'],[12,'ESO'],[16,'Bachillerato']], exams: [{ age: 17, name: 'Selectividad (PAU)', scale: 'selectividad' }], diploma: 'Título de Bachiller', tuition: 1500,
      unis: ['Universidad Complutense de Madrid','Universidad de Barcelona','Universidad Autónoma de Madrid','Universidad de Valencia','Universidad de Sevilla','Universidad de Almería'], tags: [] }),
  C('Italy','🇮🇹','it','south_euro',['Rome','Milan','Naples','Turin','Florence','Bologna'],
    { stages: [[6,'Scuola Elementare'],[11,'Scuola Media'],[14,'Liceo']], exams: [{ age: 13, name: 'Esame di Terza Media', scale: 'ten' }, { age: 17, name: 'Maturità', scale: 'maturita' }], diploma: 'Diploma di Maturità', tuition: 2000,
      unis: ['Bocconi University','Politecnico di Milano','University of Bologna','Sapienza University of Rome','University of Padua','University of Messina'], tags: [] }),
  C('Poland','🇵🇱','pl','slavic',['Warsaw','Kraków','Łódź','Wrocław','Gdańsk','Poznań'],
    { stages: [[7,'Szkoła Podstawowa'],[15,'Liceum']], exams: [{ age: 14, name: 'Egzamin Ósmoklasisty', scale: 'pct' }, { age: 17, name: 'Matura', scale: 'pct' }], diploma: 'Świadectwo Dojrzałości', tuition: 500,
      unis: ['University of Warsaw','Jagiellonian University','Warsaw University of Technology','Adam Mickiewicz University','University of Wrocław','University of Rzeszów'], tags: ['prom'] }),
  C('Russia','🇷🇺','ru','slavic',['Moscow','Saint Petersburg','Novosibirsk','Kazan','Yekaterinburg'],
    { stages: [[7,'Primary School'],[11,'Basic School'],[16,'Senior School']], exams: [{ age: 15, name: 'OGE', scale: 'pct' }, { age: 17, name: 'Unified State Exam (EGE)', scale: 'ege' }], diploma: 'Certificate of Secondary Education', tuition: 3000,
      unis: ['Moscow State University','MIPT','Saint Petersburg State University','Higher School of Economics','Kazan Federal University','Tomsk State University'], tags: ['lastbell','uniform'] }),
  C('Turkey','🇹🇷','tr','mena',['Istanbul','Ankara','Izmir','Bursa','Antalya'],
    { stages: [[6,'İlkokul'],[10,'Ortaokul'],[14,'Lise']], exams: [{ age: 13, name: 'LGS', scale: 'pct' }, { age: 17, name: 'YKS', scale: 'yks' }], diploma: 'Lise Diploması', tuition: 500,
      unis: ['Boğaziçi University','Middle East Technical University','Istanbul Technical University','Bilkent University','Ankara University','Anadolu University'], tags: ['cram'] }),
  C('Egypt','🇪🇬','ar','mena',['Cairo','Alexandria','Giza','Luxor','Port Said'],
    { stages: [[6,'Primary School'],[12,'Preparatory School'],[15,'Secondary School']], exams: [{ age: 17, name: 'Thanaweya Amma', scale: 'pct' }], diploma: 'Thanaweya Amma Certificate', tuition: 300,
      unis: ['American University in Cairo','Cairo University','Ain Shams University','Alexandria University','Mansoura University','Higher Technical Institute'], tags: ['cram','uniform'] }),
  C('Nigeria','🇳🇬','ng','africa',['Lagos','Abuja','Kano','Ibadan','Port Harcourt','Enugu'],
    { stages: [[6,'Primary School'],[12,'Junior Secondary'],[15,'Senior Secondary']], exams: [{ age: 17, name: 'WAEC (WASSCE)', scale: 'waec' }], diploma: 'WASSCE Certificate', tuition: 800,
      unis: ['University of Ibadan','University of Lagos','Covenant University','Obafemi Awolowo University','University of Nigeria, Nsukka','Federal Polytechnic'], tags: ['uniform'] }),
  C('South Africa','🇿🇦','za','za',['Johannesburg','Cape Town','Durban','Pretoria','Port Elizabeth'],
    { stages: [[6,'Foundation Phase'],[10,'Intermediate Phase'],[13,'Senior Phase'],[15,'FET Phase']], exams: [{ age: 17, name: 'Matric (NSC)', scale: 'matric' }], diploma: 'National Senior Certificate', tuition: 3000,
      unis: ['University of Cape Town','University of the Witwatersrand','Stellenbosch University','University of Pretoria','University of Johannesburg','TVET College'], tags: ['uniform','prom'] }),
  C('India','🇮🇳','in','south_asia',['Mumbai','Delhi','Bangalore','Chennai','Kolkata','Hyderabad'],
    { stages: [[6,'Primary School'],[11,'Middle School'],[14,'Secondary School'],[16,'Higher Secondary']], exams: [{ age: 15, name: 'Class 10 Boards', scale: 'pct' }, { age: 17, name: 'Class 12 Boards', scale: 'pct' }], diploma: 'Class 12 Certificate', tuition: 2000,
      unis: ['IIT Bombay','IIT Delhi','University of Delhi','Anna University','University of Mumbai','State Engineering College'], tags: ['cram','uniform'] }),
  C('China','🇨🇳','zh','east_asia',['Beijing','Shanghai','Guangzhou','Shenzhen','Chengdu','Wuhan'],
    { stages: [[6,'Primary School'],[12,'Junior Middle School'],[15,'Senior Middle School']], exams: [{ age: 14, name: 'Zhongkao', scale: 'pct' }, { age: 17, name: 'Gaokao', scale: 'gaokao' }], diploma: 'Senior Middle School Diploma', tuition: 900,
      unis: ['Tsinghua University','Peking University','Fudan University','Zhejiang University','Wuhan University','Provincial Vocational College'], tags: ['cram','uniform'] }),
  C('Japan','🇯🇵','jp','east_asia',['Tokyo','Osaka','Kyoto','Yokohama','Sapporo','Fukuoka'],
    { stages: [[6,'Elementary School'],[12,'Junior High School'],[15,'High School']], exams: [{ age: 14, name: 'High School Entrance Exam', scale: 'pct' }, { age: 17, name: 'Common Test', scale: 'center' }], diploma: 'High School Diploma', tuition: 5000,
      unis: ['University of Tokyo','Kyoto University','Keio University','Waseda University','Osaka University','Prefectural University'], tags: ['cram','uniform','cleaning'] }),
  C('South Korea','🇰🇷','ko','east_asia',['Seoul','Busan','Incheon','Daegu','Daejeon'],
    { stages: [[6,'Elementary School'],[12,'Middle School'],[15,'High School']], exams: [{ age: 17, name: 'Suneung (CSAT)', scale: 'suneung' }], diploma: 'High School Diploma', tuition: 8000,
      unis: ['Seoul National University','KAIST','Korea University','Yonsei University','Sungkyunkwan University','Regional University'], tags: ['cram','uniform','service'] }),
  C('Philippines','🇵🇭','ph','sea',['Manila','Quezon City','Cebu City','Davao City','Baguio'],
    { stages: [[6,'Elementary School'],[12,'Junior High School'],[16,'Senior High School']], exams: [{ age: 17, name: 'College Entrance Test', scale: 'pct' }], diploma: 'Senior High School Diploma', tuition: 1500,
      unis: ['University of the Philippines','Ateneo de Manila University','De La Salle University','University of Santo Tomas','Mapúa University','Provincial State College'], tags: ['uniform','prom'] }),
  C('Australia','🇦🇺','en','mixed',['Sydney','Melbourne','Brisbane','Perth','Adelaide','Hobart'],
    { stages: [[5,'Primary School'],[12,'High School']], exams: [{ age: 17, name: 'Year 12 (ATAR)', scale: 'atar' }], diploma: 'Senior Secondary Certificate', tuition: 9000,
      unis: ['University of Melbourne','Australian National University','University of Sydney','UNSW Sydney','Monash University','TAFE'], tags: ['uniform','schoolies'] }),
  C('New Zealand','🇳🇿','en','mixed',['Auckland','Wellington','Christchurch','Hamilton','Dunedin'],
    { stages: [[5,'Primary School'],[11,'Intermediate'],[13,'Secondary School']], exams: [{ age: 17, name: 'NCEA Level 3', scale: 'ncea' }], diploma: 'NCEA Level 3', tuition: 7000,
      unis: ['University of Auckland','University of Otago','Victoria University of Wellington','University of Canterbury','Massey University','Polytechnic'], tags: ['uniform','schoolies'] })
];

/* ---------- Appearance ---------- */
const SKIN_TONES = [
  { name: 'Light', hex: '#f6d7bf' }, { name: 'Fair', hex: '#e9b993' }, { name: 'Medium', hex: '#c98e62' },
  { name: 'Tan', hex: '#9a643f' }, { name: 'Deep', hex: '#5e3a24' }
];
const HAIR_COLORS = [
  { name: 'Black', hex: '#1d1a18' }, { name: 'Dark Brown', hex: '#3d2516' }, { name: 'Brown', hex: '#6e4426' },
  { name: 'Auburn', hex: '#8c3a1c' }, { name: 'Ginger', hex: '#c0551f' }, { name: 'Blonde', hex: '#d8b45a' },
  { name: 'Platinum', hex: '#ece0b6' }, { name: 'Pink', hex: '#e46aa8', dye: true }, { name: 'Blue', hex: '#3f72d6', dye: true },
  { name: 'Green', hex: '#3fa36a', dye: true }, { name: 'Purple', hex: '#8a55c9', dye: true }
];
const HAIR_STYLES = ['Short','Buzz Cut','Curly','Long','Ponytail','Bun','Afro','Bald','Wavy','Mohawk','Bob','Braids'];
const EYE_COLORS = [
  { name: 'Brown', hex: '#5b3a1e' }, { name: 'Hazel', hex: '#8b6b2e' }, { name: 'Green', hex: '#3f8a52' },
  { name: 'Blue', hex: '#3b75c4' }, { name: 'Gray', hex: '#7d8a96' }, { name: 'Amber', hex: '#b07a1c' }
];
const BUILDS = ['Slim','Average','Athletic','Curvy','Heavy'];
const SHIRTS = ['#e05a4f','#3a7bd5','#2fa36b','#f2b233','#8e5bd6','#e8789f','#3bb3c3','#5b6b7f','#d9773b'];
/* weights per region: skin (5), natural hair colors (7), eyes (6) */
const LOOKS = {
  mixed:      { skin: [4,3,2,1.5,1.2], hair: [3,3,3,.7,.5,2,.4], eyes: [4,2,1.2,2,.8,.3] },
  west:       { skin: [5,3,.8,.4,.3],  hair: [1,2,3,1,.6,2,.5],  eyes: [3,2,1.5,3,1,.3] },
  nordic:     { skin: [6,2,.4,.2,.2],  hair: [.4,1,2,.4,.4,4,2], eyes: [.6,.6,1.5,5,2,.2] },
  south_euro: { skin: [2,4,2,.4,.1],   hair: [3,4,3,.5,.2,.6,.1],eyes: [5,3,1,1,.5,.4] },
  slavic:     { skin: [5,3,.5,.1,.1],  hair: [1,2,3,.5,.3,2,.5], eyes: [2,1,1.5,3,2.5,.2] },
  latam:      { skin: [1,3,4,2,1],     hair: [5,4,2,.3,.1,.4,0], eyes: [7,2,.5,.3,.2,.5] },
  mena:       { skin: [.5,3,4,1.5,.3], hair: [6,4,1,.2,0,.1,0],  eyes: [8,2,.5,.2,.2,.8] },
  africa:     { skin: [0,0,.4,3,6],    hair: [10,1,0,0,0,0,0],   eyes: [10,.5,0,0,0,.5] },
  za:         { skin: [1,.5,1,2.5,4],  hair: [6,2,1,0,0,.5,0],   eyes: [6,1,.5,.5,.2,.3] },
  south_asia: { skin: [0,1,4,3,1],     hair: [10,2,.3,0,0,0,0],  eyes: [10,1,.2,0,0,.5] },
  east_asia:  { skin: [3,4,1,.2,0],    hair: [10,2,.3,0,0,0,0],  eyes: [10,.5,0,0,0,.5] },
  sea:        { skin: [.5,2,4,2,.3],   hair: [10,2,.3,0,0,0,0],  eyes: [10,.5,0,0,0,.5] }
};
const TRAITS = ['Cheerful','Grumpy','Generous','Stingy','Funny','Shy','Ambitious','Lazy','Kind','Jealous','Wise','Dramatic','Adventurous','Nerdy','Loyal','Hot-headed'];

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
  'Strep Throat':       { drain: 3,  cure: 0.95, cost: 200,   selfHeal: 0.4 },
  'Food Poisoning':     { drain: 4,  cure: 0.95, cost: 250,   selfHeal: 0.9 },
  'Bronchitis':         { drain: 4,  cure: 0.9,  cost: 400,   selfHeal: 0.6 },
  'Chickenpox':         { drain: 3,  cure: 0.9,  cost: 200,   selfHeal: 0.8, maxAge: 14 },
  'Measles':            { drain: 5,  cure: 0.85, cost: 400,   selfHeal: 0.7, maxAge: 16, lethal: 0.01 },
  'Asthma':             { drain: 1,  cure: 0.4,  cost: 600 },
  'Allergies':          { drain: 0,  cure: 0.5,  cost: 300,   happyDrain: 2 },
  'Eczema':             { drain: 0,  cure: 0.5,  cost: 300,   looksDrain: 2, selfHeal: 0.15 },
  'Migraines':          { drain: 1,  cure: 0.6,  cost: 500,   minAge: 12, selfHeal: 0.2 },
  'Anxiety':            { drain: 1,  cure: 0.5,  cost: 1200,  minAge: 12, happyDrain: 6, selfHeal: 0.2 },
  'Depression':         { drain: 1,  cure: 0.5,  cost: 1500,  minAge: 13, happyDrain: 8, selfHeal: 0.2 },
  'Insomnia':           { drain: 1,  cure: 0.6,  cost: 600,   minAge: 15, happyDrain: 4, selfHeal: 0.3 },
  'Appendicitis':       { drain: 10, cure: 0.97, cost: 8000,  lethal: 0.08 },
  'Pneumonia':          { drain: 7,  cure: 0.85, cost: 3000,  selfHeal: 0.35, lethal: 0.02 },
  'Tuberculosis':       { drain: 8,  cure: 0.8,  cost: 4000,  lethal: 0.03 },
  'Hepatitis':          { drain: 5,  cure: 0.6,  cost: 6000,  minAge: 16 },
  'Malaria':            { drain: 8,  cure: 0.85, cost: 500,   lethal: 0.04, countries: ['Nigeria','India','Philippines','Brazil'] },
  'Dengue Fever':       { drain: 6,  cure: 0.9,  cost: 600,   selfHeal: 0.6, lethal: 0.01, countries: ['Brazil','Mexico','India','Philippines'] },
  'Lupus':              { drain: 3,  cure: 0.15, cost: 5000,  minAge: 15 },
  'Kidney Stones':      { drain: 4,  cure: 0.9,  cost: 4000,  minAge: 25, selfHeal: 0.3 },
  'High Blood Pressure':{ drain: 2,  cure: 0.5,  cost: 800,   minAge: 35 },
  'Diabetes':           { drain: 2,  cure: 0.2,  cost: 2000,  minAge: 30 },
  'Gout':               { drain: 2,  cure: 0.5,  cost: 900,   minAge: 40 },
  'Heart Disease':      { drain: 5,  cure: 0.35, cost: 20000, minAge: 45, lethal: 0.03 },
  'Cancer':             { drain: 8,  cure: 0.4,  cost: 50000, minAge: 30, lethal: 0.06, selfHeal: 0.05 },
  'Shingles':           { drain: 3,  cure: 0.8,  cost: 700,   minAge: 50, selfHeal: 0.6 },
  'Glaucoma':           { drain: 1,  cure: 0.4,  cost: 3000,  minAge: 50 },
  'Arthritis':          { drain: 1,  cure: 0.3,  cost: 1500,  minAge: 50 },
  'Osteoporosis':       { drain: 2,  cure: 0.3,  cost: 2000,  minAge: 55 },
  "Parkinson's Disease":{ drain: 4,  cure: 0.02, cost: 15000, minAge: 60 },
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

/* caught: chance of arrest, loot: [min,max] cash, years: sentence range */
const CRIMES = {
  vandalism:  { name: 'Vandalism', icon: '🎨', min: 10, caught: 0.25, loot: [0, 0], years: [0, 1], verb: 'spray-painted a wall downtown' },
  shoplift:   { name: 'Shoplifting', icon: '🛍️', min: 12, caught: 0.25, loot: [20, 300], years: [0, 1], verb: 'shoplifted some items' },
  pickpocket: { name: 'Pickpocketing', icon: '👛', min: 14, caught: 0.3, loot: [10, 600], years: [0, 2], verb: 'picked a stranger\'s pocket' },
  assault:    { name: 'Assault', icon: '👊', min: 14, caught: 0.45, loot: [0, 0], years: [1, 5], verb: 'beat up a random stranger' },
  burglary:   { name: 'Burglary', icon: '🏚️', min: 16, caught: 0.35, loot: [200, 8000], years: [1, 4], verb: 'burgled a house' },
  drugs:      { name: 'Drug Dealing', icon: '💊', min: 16, caught: 0.35, loot: [500, 20000], years: [2, 8], verb: 'sold drugs on a street corner' },
  arson:      { name: 'Arson', icon: '🔥', min: 14, caught: 0.4, loot: [0, 0], years: [3, 10], verb: 'set an abandoned warehouse on fire' },
  gta:        { name: 'Grand Theft Auto', icon: '🚘', min: 16, caught: 0.4, loot: [3000, 30000], years: [2, 6], verb: 'stole a car and sold it' },
  cyber:      { name: 'Hacking', icon: '💻', min: 15, caught: 0.3, loot: [1000, 150000], years: [2, 10], verb: 'hacked into a company\'s bank accounts', smarts: 60 },
  embezzle:   { name: 'Embezzlement', icon: '💼', min: 18, caught: 0.35, loot: [0, 0], years: [2, 8], verb: 'embezzled money from my employer', job: true },
  bank:       { name: 'Bank Robbery', icon: '🏦', min: 18, caught: 0.6, loot: [20000, 500000], years: [5, 20], verb: 'robbed a bank' }
};
