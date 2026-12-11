"""
Import Year 1 & 2 ECLPE SDMS student lists into Neon Postgres, replacing active class rosters
cleanly while deduplicating by admission_no (Student Code) and LOWER(full_name).
"""

import asyncio
import os
import uuid
from typing import Dict, List, Tuple
import asyncpg

DB_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://neondb_owner:npg_zdkBow4S2qXL@ep-spring-math-bdmeezre-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require",
)

CLASSES_DATA: Dict[str, List[Tuple[str, str]]] = {
    "2 ECLPE A": [
        ("210306190010", "ABAHIRE DENYS"),
        ("220309190638", "ABAYISENGA ALEXIS"),
        ("240803163492", "BYIRINGIRO JEAN BOSCO"),
        ("570510181491", "BYUKUSENGE CENTHIA"),
        ("410501160589", "DUSABIMANA Yvette"),
        ("410306200343", "HAKUZIMANA Fabrice"),
        ("371505230304", "IGIRIMBABAZI Sixbert"),
        ("360205190110", "IMENYABAYO DIANE"),
        ("511404160801", "IMPANO GANZA KELIA"),
        ("561207210656", "IRADUKUNDA JEAN PAUL"),
        ("530305220352", "IRAKOMEYE NSHUTINZIZA Philemon"),
        ("550105182649", "IRAKOZE Albert"),
        ("561007190140", "IRAKOZE Claire"),
        ("130911160167", "IRAKOZE Naome"),
        ("550605211169", "IRANKUNDA VIANNEY"),
        ("370609190474", "IRASUBIZA Dorcas"),
        ("130218220008", "IRATUZI LOYCE GRACE"),
        ("251611160654", "ISHIMWE DIANE"),
        ("520703212394", "IZATURENGERA JEAN SYLVERE"),
        ("110208210599", "KWIZERA PATRICK"),
        ("361502220222", "KWIZERA Steven"),
        ("550707220171", "MANIRAGENA VALENTINE"),
        ("361808230159", "MUGABONIHERA FABRICE"),
        ("110405160165", "MUGISHA VIVIE FAO"),
        ("550601191246", "MUHAWENIMANA RACHEL"),
        ("550601191194", "MUKIZA CARLOS"),
        ("220306230036", "MURAGIJEMARIYA Anne Marie"),
        ("560107200119", "NIRERE Joselyne"),
        ("561006200275", "NIYINGABIRA Anitha"),
        ("550505192138", "NIYONKURU PASCIFIQUE"),
        ("550605230432", "NTAKIRUTIMANA JEANNE D'ARC"),
        ("350601230183", "NYIRANTEZIMANA Alfonsine"),
        ("550702220383", "SEMANA ELYSEE"),
        ("241102191360", "SHEMA PHILBERT"),
        ("260933210364", "TISANI DANIEL"),
        ("560102220375", "TUMUKUNDE ERNESTINE"),
        ("550106190235", "TUYAMBAZE Olivier"),
        ("121304160012", "TUYIZERE EVELYNE"),
        ("231004190273", "TUYUBAHE JOEL"),
        ("430907200115", "TWIRINGIRIMANA GRACE"),
        ("231203191110", "UMUNYURWA GISELE"),
        ("221103230217", "UMWALI ESTHELLA"),
        ("551203161026", "UWAMAHORO BENITHA"),
        ("511201191146", "UWASE LILIOSE"),
        ("210116150891", "UWASE Stella"),
        ("550601151432", "UWAYEZU JUDITH"),
        ("121108161639", "UWAYO BENITHA"),
        ("270402160672", "UWIDUHAYE CLEMENTINE"),
        ("280519211115", "UWIDUHAYE Emmanuel"),
        ("210406161127", "UWIDUHAYE Grace"),
        ("271202230073", "Uwineza Noella"),
        ("110603160810", "UWIZEYIMANA ORNELLA"),
    ],
    "1 ECLPE B": [
        ("240804190467", "CYUSA KELLY SMITH"),
        ("560203230260", "DUSHIMIMANA PHILOMENE"),
        ("550905200432", "GIRAMAHORO MARIE MADALLINE"),
        ("280507161203", "IHIMBAZWE Jehovanis"),
        ("240801220252", "IRADUKUNDA KEVINE"),
        ("121406171124", "Irafasha Olivier"),
        ("360916180080", "IRANEJEJE AIMEE LORRAINE"),
        ("511004210828", "ISHIMWE Grace"),
        ("241107190253", "ISHIMWE KEVIN BRAVO"),
        ("450301180271", "ISHIMWE YUNUS"),
        ("550204160620", "ITUZE DIVINE QUEEN"),
        ("431012160411", "IZIBYOSE JEANINE"),
        ("210802171012", "KAMIKAZI MUNEZERO HONETTE"),
        ("450103190924", "MANISHIMWE Leoncie"),
        ("430701190713", "MUHIRWA ASIFIWE"),
        ("560202150400", "MUKANSANGA Faida"),
        ("520904210437", "MUKESHIMANA Bebe"),
        ("221309190401", "MUTIMUTUJE Solange"),
        ("221310161424", "Ndizihiwe Muhirwa Blaise"),
        ("260411173480", "NIRERE Ezra"),
        ("530215200532", "NIYIBIZI MOISE"),
        ("330205190551", "NIYOMUGABO SALOMON"),
        ("530623220264", "NIYOMUKIZA LAILLAH"),
        ("430214230253", "NIYONKURU MUCYO HERACLIDE BENIS"),
        ("430701160250", "RUKUNDO EGIDE"),
        ("550507150553", "SHUKURU RENATHA"),
        ("331127201037", "TUYIKORERE MOISE"),
        ("260603220303", "TUYIZERE Jean Pierre"),
        ("230604171408", "TUYIZERE Valens"),
        ("450323161284", "UMUHOZA AIMEE JUSTINE"),
        ("550603220376", "UMWARI Claudine"),
        ("430701190511", "UWASE LILIANE"),
        ("330311150750", "UWIHIRWE Polette"),
        ("280803230511", "UWIMBABAZI SANDRINE"),
        ("431303200390", "UWINEZA MARIE CLAIRE"),
        ("361102170595", "UWIRAGIYE Francine"),
    ],
    "1 ECDLPE A": [
        ("220107170928", "DUFITEYEZU Blaise"),
        ("241107170132", "GIHOZO JEAN MARIE VIANNEY"),
        ("230701210272", "GIKUNDIRO Noelle"),
        ("550603220125", "IGIRANEZA Clesance"),
        ("210802191026", "IRADUKUNDA HENRIETTE"),
        ("121008220964", "IRAKOZE DONATIEN"),
        ("551202190153", "IRAKOZE Magnifique"),
        ("231002160006", "IRASUBIZA DIANE"),
        ("311035200133", "IRASUBIZA Pacifique"),
        ("361505180959", "IRATSINZE BONHEUR"),
        ("550505192068", "IYAMUREMYE VIANNEY"),
        ("520914190051", "KAYITESI Allen"),
        ("560715171639", "MIZERO Aimable"),
        ("430701160041", "MPABWANIMANA CEDRICK"),
        ("550506220410", "MUGENI Hope"),
        ("340901160702", "MUHAWENAYO SIRILO"),
        ("110306200546", "MUHAWENIMANA CLEMANCE"),
        ("421204191037", "MUKAMURENZI DALIA"),
        ("310902170432", "MUKANDAYISENGA Donatha"),
        ("550805181309", "MUKATWIRINGIYIMANA Edinance"),
        ("241203161148", "MUTUYIMANA JUVENTINE"),
        ("430203220291", "MUVANDIMWE ESTHER"),
        ("530819200215", "NISINGIZWE ADELINE"),
        ("231206170843", "Niyogushimwa Belise"),
        ("521419230162", "NTAWUYIRUSHAMABOKO Marie Chantal"),
        ("210803160668", "NTAWUYIRUSHINTEGE Emmanuel"),
        ("550204191336", "NYIRABAHIRE OLIVE"),
        ("541204160229", "TUYITURIZE Emelence"),
        ("550602213577", "TUYIZERE GAD"),
        ("360105190190", "UJENEZA NADIA"),
        ("530305161055", "UKWIBISHAKA Gilbert"),
        ("560203172332", "UMUHOZA SANDRINE"),
        ("280511201031", "UWASE Chance Honette"),
        ("260211220091", "UWASE MUGISHA Divine"),
        ("270101190154", "UWAYISENGA Marie Josée"),
        ("310515220182", "UWERA SABINE"),
        ("540206220790", "UWINGENEYE Marthe"),
        ("560203160834", "VUMIRIYA AGNES"),
    ],
    "1 SSLE D": [
        ("441506160161", "ABAYISENGA LEONCIE"),
        ("121501171016", "BANANAYO DISA FRANK"),
        ("360307160499", "BIKORIMANA Fabrice"),
        ("521211200155", "DUSHIME Lea"),
        ("361014220242", "HAPPY MARLEY ELIAS"),
        ("240305190005", "IGIHOZO BLESS SAMUELLA"),
        ("210907181736", "IMANIRAKOZE GIHOZO Emeline"),
        ("241204160301", "INGABIRE DENYSE"),
        ("121108190489", "IRADUKUNDA BYARUGABA JOANNA"),
        ("550203190325", "IRAKOZE ELISE"),
        ("281211220396", "IRANSHUBIJE SEBASTIEN"),
        ("451502172425", "IRASUBIZA DELPHINE"),
        ("241412200201", "ISHIME TETA Ketia"),
        ("550203220026", "ISHIMWE CLARISSE"),
        ("270901160155", "ISHIMWE UJENEZA GENTILLE"),
        ("520917220044", "ISIMBI ERINDA ASIA NICOLE"),
        ("560518190020", "MANIRAFASHA Romeo Prince"),
        ("541215200264", "MANIRAGABA Eric"),
        ("230223200103", "Maniragaba Simon"),
        ("430108160409", "MANISHIMWE CONSOLEE"),
        ("550203170392", "MUGABEKAZI JEANNETTE"),
        ("230701160320", "MUKAMURENZI JOYEUSE"),
        ("551104230430", "MUSABYIMANA Christine"),
        ("330307160305", "NDAYIZEYE FABRICE"),
        ("360210191292", "NIYIGABA ABRAHAM"),
        ("251704160296", "NIYIGENA Jean Claude"),
        ("281211190503", "NIYITEGEKA SAMSON"),
        ("280502220141", "NIYOGISUBIZO Marceline"),
        ("360307190277", "NIYOMUKIZA Wivine"),
        ("310113190191", "Nshimyimana Dany Reponse"),
        ("240508160408", "SIBOMANA JANVIER"),
        ("521309232316", "TURIKUMWENIMANA EDSON"),
        ("521309202492", "UMUHOZA Egidie"),
        ("260407191057", "UMUHOZA Fabien"),
        ("271205183420", "UMUMARARUNGU INNOCENTE"),
        ("280409160452", "UWACU SANDRINE"),
        ("270411160367", "UWAMBAJIMANA ALINE"),
        ("360907210638", "UWASE CYUZUZO JOYEUSE"),
        ("260302171851", "Uwingeneye Adelphine"),
    ],
    "1 SSLE A": [
        ("531412171902", "BUSINGE GRACE"),
        ("360210190867", "EMERIYOMANA Emerance"),
        ("521006181140", "HABUMUGISHA THEOPHILE"),
        ("241406160939", "HIMBAZA UWERA MARIE ROSE"),
        ("280702171001", "IGIHOZO UMUKUNDWA JOSELYNE"),
        ("331220220351", "IGIRANEZA SANGWA Paterne"),
        ("361505150827", "IGIRIMPUHWE NOELLA"),
        ("281006190346", "IRABARUTA ANITHA HONETTE"),
        ("360307161101", "ISHIMWE FRANCINE"),
        ("260916160211", "ISHIMWE Jonathan"),
        ("120502220978", "Isimbi mucyo allen"),
        ("361505150739", "IZABAYO ELYSE"),
        ("540426220050", "KABATESI Betty"),
        ("571107190044", "KWIZERA Patiance"),
        ("361101190425", "MBABAZI NICE GIFT"),
        ("361003191128", "MIKA EL SHADAI"),
        ("221110171287", "MUGISHA Emmanuel"),
        ("271209200366", "MUGISHA PATIENCE"),
        ("230316160051", "MUGISHA VINCENT"),
        ("310906171067", "MUGWANEZA Aisha"),
        ("360302160428", "MUKAMUGISHA ANITHE"),
        ("330311200330", "MWISENEZA JIMMY"),
        ("360103191697", "NDAGIJIMANA FAHIMU"),
        ("280410160555", "Ndatibigwibyayo Kevin"),
        ("360306190443", "NDAYISHIMIYE CLAUDE"),
        ("570405190330", "NIYOMUGABO Claude"),
        ("260932210395", "NIYONZIMA Pacifique"),
        ("431419170876", "NSABIMANA Aime Souvenir"),
        ("361504171116", "NSHUTIYABATO STYVEN"),
        ("550601191077", "NTAWUHIGANAYO Oscar"),
        ("230404172134", "NZARUBARA Emmanuel"),
        ("421504230103", "UMUHOZA Lucie"),
        ("110504191397", "UMUNYURWA AGENASTA"),
        ("270513170536", "UMURAZA Adeline"),
        ("550305210752", "UWAMWIZA Claudine"),
        ("310312230824", "UWASE Gabby"),
        ("251704230486", "UWASE Kelly"),
        ("250803200414", "UWASE NTWALI PARFAIT"),
        ("330311190145", "UWIMPUHWE GISELE"),
        ("441506160344", "UWINEZA Claudine"),
    ],
    "1 SSLE C": [
        ("550205220361", "ALPHA MWAMINI SIELA"),
        ("551003230090", "BATAGATIFU BENJAMIN"),
        ("231308230332", "BIZUMUREMYI Theogene"),
        ("451615200111", "BWIZA ALIANE"),
        ("410503160280", "DUSENGIMANA Moise"),
        ("520410200247", "IMANIZABAYO EMMANUEL"),
        ("560602220014", "INEZA CYNTHIA"),
        ("530807200049", "INEZA Juan Peace"),
        ("550204160852", "IRADUKUNDA Luqman"),
        ("121406171124", "Irafasha Olivier"),
        ("311305230125", "KABAGIRE OLIVE"),
        ("310312230341", "KAZUBA Cynthia"),
        ("550203190510", "MANZI JUSTIN"),
        ("240809200094", "MUGISHA Modeste"),
        ("370712181893", "MUHAWENIMANA CECILE"),
        ("210709161077", "MUJAWAYESU BLANDINE"),
        ("551104230456", "MUKAMUTESI Sylivie"),
        ("450506230398", "MUKAYIGIRE HENRIETTE"),
        ("260501230793", "MUNEZERO ISIMBI BENISE"),
        ("241202190283", "NDAGIJIMANA CLEMENT"),
        ("220805190343", "NDAYISENGA Joseph"),
        ("220707190581", "NDAYISENGA PEACE GHISLAIN"),
        ("310107200282", "NDUWAYO Philippe"),
        ("371202200225", "NGIRABAKUNZI Denys"),
        ("210911200167", "NIRAGIRE JEANNETTE"),
        ("221309190469", "NKUNDIMANA Anaclet"),
        ("241201160370", "NTITANGURANWA JEAN BOSCO"),
        ("370625160646", "NYIRANEZA Francine"),
        ("280602161638", "NYIRANSABIMANA Cynthia"),
        ("361101230231", "RAHAY ROY JOHNY KENNEDY"),
        ("260406191584", "RINGUYENEZA Emmanuel"),
        ("550702220640", "RUGERO CHANCE"),
        ("210615230142", "Sinzinkayo Light Obama"),
        ("431408190216", "TUYISHIMIRE DIANE"),
        ("520107210606", "TUYISHIMIRE ESTHER"),
        ("250304190613", "UMURERWA FANNY"),
        ("251610172672", "UWAMAHORO JOSIANNE"),
        ("221002171874", "UWAMAHORO Vestine"),
        ("430907160084", "UZAYISENGA HONORINE"),
        ("550410140018", "VIZIYO KHARIFA"),
    ],
    "1 SSLE B": [
        ("521417220123", "AHIBONEYE PACIFIQUE"),
        ("280302160039", "AKINGENEYE BENITHA"),
        ("550407160089", "BATETESHE Daughter Vanessa"),
        ("571306190515", "BAYUBAHE Christella"),
        ("421204190986", "BISINGIZOBYIMANA EMELYNE"),
        ("550303190620", "BYUKUSENGE HOSIANE"),
        ("281211160003", "CYUZUZO CHANTAL"),
        ("330305160798", "CYUZUZO SEDRIC"),
        ("350412190088", "DUSINGIZIMANA BELINE"),
        ("210805200423", "GIKUNDIRO DEVOTHA"),
        ("521332200478", "HAGENIMANA INNOCENT"),
        ("310811170665", "Hakizimana Francois"),
        ("361206162013", "HIRWA JEAN BOSCO"),
        ("531412171879", "IGIRANEZA MOISE"),
        ("210603190033", "IHIRWE RUGEMA PAMELLA"),
        ("570514180262", "IKITEGETSE ODREILLE"),
        ("361505230396", "IRADUKUNDA JOSELINE"),
        ("260411161055", "IRADUKUNDA Paulin"),
        ("521320230018", "Iradukunda Sangwa Henriette"),
        ("230311200290", "IRAKOZE Nina Gloria"),
        ("561301230527", "IRISA JURU Hope"),
        ("550905181705", "ISHIMWE NELSON"),
        ("361505230147", "MIZERO MERVEUX"),
        ("370824190037", "MUHIRWA GILBERT"),
        ("221203171362", "NISHIMWE Rosine"),
        ("360806230123", "NIYITANGA Emmanuel"),
        ("230403180345", "NIYOKWIZERWA Clementine"),
        ("220402170289", "NIYOMUGABO Irenee"),
        ("220906171674", "NIYOMUKIZA Faustin"),
        ("360307190297", "NYIRANEZA Gaudence"),
        ("551005190379", "SHEMA CONFIANCE"),
        ("360203190128", "UKWISHATSE Remy"),
        ("361505161694", "UMUHUZA ANTOINETTE"),
        ("271208181181", "UMURERWA Fanny"),
        ("250204182674", "UMUTESI Delphine"),
        ("260915160838", "UMUTESI Sonia"),
        ("431016200165", "UNYUZESE IRAKOZE PARFAITE"),
        ("260406162192", "UWIHANGANYE Seveline"),
        ("310804170425", "UWIMANA Esperance"),
        ("550504151445", "YUSIRA UMUSARAMA"),
    ],
    "1 SME C": [
        ("521102220256", "ABANYAMUGISHA Eric"),
        ("280519200527", "AKAYEZU Fabrice"),
        ("260107180691", "BIKORIMANA Jean"),
        ("370618200147", "CYUZUZO FRANCOISE"),
        ("220603161599", "GAHIZI David"),
        ("540103160373", "HIMBAZA Nestor"),
        ("360807190254", "IBANITUZE Thierry"),
        ("360202170258", "IGIRANEZA Esron"),
        ("221310161142", "Igisubizo Mahoro Joselyne"),
        ("210709161057", "IMANISHIMWE claudine"),
        ("560605190318", "INGABIRE AIME LILIANE"),
        ("571011190164", "IRADUKUNDA JANVIERE"),
        ("361101171188", "IRAKOZE ANTOINETTE"),
        ("240309200151", "IRAKOZE Esther"),
        ("571501190609", "IRAKOZE SEDRICK"),
        ("230505181883", "ISHIMWE Verediane"),
        ("120102160027", "Kamikazi Leontine"),
        ("231005172713", "MUNEZERO Fabrice"),
        ("250504170617", "MUNEZERO VANISA"),
        ("231205211337", "MURIZA Aime"),
        ("280902190418", "Musabyimana Jonathan"),
        ("361711190693", "NICYOGIHE Amos"),
        ("210102210315", "NIYOMUFASHA DIVINE"),
        ("271202230223", "Niyomugabo Jean de Dieu"),
        ("361206191301", "NIYONAGIZE EMMANUEL"),
        ("240613160164", "NIYONKURU Diane"),
        ("280519200345", "NIZEYIMANA MUHIRE Gilbert"),
        ("530616190369", "NSABIMANA JEAN BOSCO"),
        ("311201190213", "NSENGIYUMVA Innocent"),
        ("260111160423", "NSHIMIYIMANA Frank"),
        ("530402211291", "NSHIMIYIMANA Gervas"),
        ("330512200946", "NTIVUGURUZWA Aime"),
        ("530304191524", "NYIRABURANGA Soline"),
        ("451822190980", "NZAYITURIKI DAVID"),
        ("280102220006", "RUGIRA ISABWE KEVIN"),
        ("550807190530", "TUYAMBAZE EMILE"),
        ("571504230253", "TUYIZERE EMMANUEL"),
        ("520704162709", "TWIZERANE Anitha"),
        ("570608200408", "umurerwa evelyne"),
        ("431108200182", "USENGIMANA RICHARD"),
        ("240109190159", "UWIDUHAYE Clemence"),
    ],
    "1 MSE B": [
        ("280901200550", "BYIRINGIRO REGIS"),
        ("211003210357", "CYUBAHIRO Pacifique"),
        ("121105171376", "IGIRANEZA CLAUDINE"),
        ("220305171249", "IGIRANEZA INNOCENT"),
        ("241201160192", "IRAKOZE REGIS"),
        ("120431150009", "ISHIMWE Raissa"),
        ("571306190403", "KEZA Aimee Renia"),
        ("370209190089", "MAHORO Nadia"),
        ("570402190483", "MANISHIMWE Jehoshafat"),
        ("221004161453", "MASENGESHO DEBORAH"),
        ("550807190526", "MUGIRANEZA MICHEL"),
        ("280511190800", "MUKAMA JABO Right"),
        ("240508230021", "MUNYENTWARI Theogene"),
        ("571010230353", "MUTESIWASE Diane"),
        ("271202171248", "Mutsinzi Fabrice"),
        ("220902161022", "MUYOBOKE MWAMI Thimotee"),
        ("260404160865", "NDAYISHIMIYE FABIEN"),
        ("240305190635", "NISINGIZWE Divine"),
        ("510102220261", "NIYIKIZA PRINCE"),
        ("210619210382", "NIYITEGEKA CLEMENT"),
        ("220201160181", "NIYOGISUBIZO Elissa"),
        ("330306230449", "NIYOGISUBIZO JEAN CLAUDE"),
        ("220905161242", "NIYOGUSENGA Annette"),
        ("250801181066", "NIYOKWIZERWA Solange"),
        ("130143220579", "NIYOMUKIZA MELODY"),
        ("510804200592", "NIYOMUNGERI Nelson"),
        ("220107160559", "NIYOMWUNGERI VIRGINIE"),
        ("250604190704", "NSABIMANA Jean Paul"),
        ("531106200351", "NSENGIMANA Alphonse"),
        ("220404190502", "NSENGIMANA SERGE"),
        ("210115200192", "NSENGIYUMVA Thierry"),
        ("520358200049", "NYIRAHABIMANA Valeria"),
        ("121203172424", "TUYISHIMIRE Olivier"),
        ("210703220152", "UMUTONI Kevine"),
        ("260209171244", "UWAYEZU IZERE GISELE"),
        ("220305171296", "UWAYEZU RACHEL NAOME"),
        ("210708161237", "UWERA NOELA"),
        ("310308182534", "UWITURIJE Vanessa"),
        ("360308190518", "UZAYISENGA Dieudonne"),
        ("321307220336", "YAMFASHIJE Liberathe"),
    ],
    "1 MSE A": [
        ("510407161034", "AKIRISEZERANO Chapedrene"),
        ("521105160089", "BYUKUSENGE Divine"),
        ("370625200413", "CYUZUZO VANISSA"),
        ("241402190978", "DUSENGIMANA Divine"),
        ("250909200343", "DUSHIMIMANA DAVIDE"),
        ("571407190466", "DUSHIMIRIMANA ADELINE"),
        ("120402160338", "GASARO Belyse"),
        ("241008160554", "GISUBIZO CYIZA THIERRY"),
        ("121048200277", "HIRWA INGABIRE Arsene"),
        ("450903190316", "IGIRANEZA Jean Paul"),
        ("360205170507", "INGABIREYIMANA Rosine"),
        ("370217230244", "IRADUKUNDA Felix"),
        ("121130220445", "IRADUKUNDA KEILA"),
        ("220204170313", "IRADUKUNDA PACIFIQUE"),
        ("570603200656", "ISHIMWE Belyse"),
        ("510405220098", "ISHIMWE DIEU AIME"),
        ("511408220303", "ISHIMWE KEVINE"),
        ("210109170687", "ITANGISHAKA RICHARD"),
        ("550807150636", "KUNDABOSE JEAN LUIS"),
        ("550905160456", "Kwizera Billard"),
        ("241104220207", "MALAYIKA REGINE"),
        ("271206150036", "MBABAZI MICHELLA"),
        ("221309230293", "MUHIRE KEVIN JEAN PIERRE"),
        ("521231220141", "MUMARARUNGU Ruth"),
        ("550501160313", "MUNEZERO ASSIAT"),
        ("310312190114", "MURENZI SHEMA Kevin"),
        ("220905173862", "MUSHIMIYIMANA Marie Goretti"),
        ("571011220979", "MUSONI BUTOYI Pascaline"),
        ("260606250153", "NEKESHA Ruth"),
        ("230204190449", "NIYOGISUBIZO PATRICK"),
        ("571305190750", "Niyokwizerwa Elyse"),
        ("570205181614", "NIYOKWIZERWA Fabrice"),
        ("260411180530", "NIZEYIMANA Aime"),
        ("370115200081", "NYIRAHAGENIMANA ENATHE"),
        ("241002181137", "NZAMURAMBAHO Frederic"),
        ("241202190293", "TUYISHIMIRE GERMAINE"),
        ("270111190352", "TUYIZERE Adeline"),
        ("241002160366", "TUYIZERE Samuel"),
        ("221108170967", "UWAMAHORO BAZILICE"),
        ("361101190432", "UWINEZA JOSIANNE"),
    ],
}


async def main():
    conn = await asyncpg.connect(DB_URL)
    cls_rows = await conn.fetch("SELECT id, display_name FROM acad.classes")
    class_by_name = {r["display_name"].strip(): r["id"] for r in cls_rows}

    # Preload existing students for fast in-memory deduplication
    existing_rows = await conn.fetch("SELECT id, admission_no, full_name FROM people.students")
    by_adm = {r["admission_no"].strip().lower(): r["id"] for r in existing_rows if r["admission_no"]}
    by_name = {r["full_name"].strip().lower(): r["id"] for r in existing_rows if r["full_name"]}

    for cname, rows in CLASSES_DATA.items():
        cid = class_by_name.get(cname)
        if not cid:
            print(f"[SKIP] Class '{cname}' not found")
            continue

        seen_c, seen_n = set(), set()
        new_students = []
        update_students = []
        target_ids = []

        for code, full_name in rows:
            c_low = code.strip().lower()
            n_low = full_name.strip().lower()
            if c_low in seen_c or n_low in seen_n:
                continue
            seen_c.add(c_low)
            seen_n.add(n_low)

            sid = by_adm.get(c_low) or by_name.get(n_low)
            if sid:
                update_students.append((code.strip(), full_name.strip(), sid))
            else:
                sid = uuid.uuid4()
                parts = full_name.strip().split(None, 1)
                sur = parts[0] if parts else full_name
                giv = parts[1] if len(parts) > 1 else ""
                new_students.append((sid, code.strip(), full_name.strip(), sur, giv))
                by_adm[c_low] = sid
                by_name[n_low] = sid
            target_ids.append(sid)

        if new_students:
            await conn.executemany(
                """
                INSERT INTO people.students (id, admission_no, full_name, surname, given_names, status, created_at, updated_at)
                VALUES ($1, $2, $3, $4, $5, 'ACTIVE', NOW(), NOW())
                """,
                new_students,
            )
        if update_students:
            await conn.executemany(
                "UPDATE people.students SET admission_no = $1, full_name = $2, updated_at = NOW() WHERE id = $3",
                update_students,
            )

        # Withdraw previous active enrollments in this class not in target_ids
        await conn.execute(
            """
            UPDATE people.enrollments
            SET status = 'WITHDRAWN', left_on = CURRENT_DATE
            WHERE class_id = $1 AND status = 'ACTIVE' AND NOT (student_id = ANY($2::uuid[]))
            """,
            cid,
            target_ids,
        )

        # Deactivate other active enrollments for these students
        await conn.execute(
            """
            UPDATE people.enrollments
            SET status = 'PROMOTED', left_on = CURRENT_DATE
            WHERE student_id = ANY($1::uuid[]) AND class_id <> $2 AND status = 'ACTIVE'
            """,
            target_ids,
            cid,
        )

        # Reactivate existing enrollments in this class
        await conn.execute(
            """
            UPDATE people.enrollments
            SET status = 'ACTIVE', left_on = NULL
            WHERE student_id = ANY($1::uuid[]) AND class_id = $2 AND status <> 'ACTIVE'
            """,
            target_ids,
            cid,
        )

        # Insert missing enrollments for this class
        existing_enr = await conn.fetch(
            "SELECT student_id FROM people.enrollments WHERE class_id = $1 AND student_id = ANY($2::uuid[])",
            cid,
            target_ids,
        )
        have_enr = {r["student_id"] for r in existing_enr}
        to_insert = [(sid, cid) for sid in target_ids if sid not in have_enr]
        if to_insert:
            await conn.executemany(
                "INSERT INTO people.enrollments (id, student_id, class_id, status, joined_on) VALUES (gen_random_uuid(), $1, $2, 'ACTIVE', CURRENT_DATE)",
                to_insert,
            )

        print(f"  {cname}: {len(target_ids)} unique students ({len(new_students)} new, {len(update_students)} existing, {len(to_insert)} newly enrolled)", flush=True)

    await conn.close()
    print("Done importing Year 1 & 2 ECLPE SDMS lists.")


if __name__ == "__main__":
    asyncio.run(main())
