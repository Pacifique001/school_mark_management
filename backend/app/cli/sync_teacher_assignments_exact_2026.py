"""
Sync people.teacher_assignments for all 45 teachers to match the provided sheet *as it is*
(removing stale assignments not in the sheet and inserting all assignments from the sheet).
"""

import asyncio
import csv
import io
import os
import re
import uuid
from typing import Dict, List, Optional, Set, Tuple

import asyncpg
from argon2 import PasswordHasher

DB_URL = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://neondb_owner:npg_zdkBow4S2qXL@ep-spring-math-bdmeezre-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require",
)

SHEET_CSV = r"""No,Teacher's names,Email,Assigned Subjects,Class
1,Kwizera Erneste,kwizererneste@gmail.com,-Professional Ethics for Teachers                 ,Y1 MSEA
,,,,Y1MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,-Theories and Practice of Teaching and Learning (TPTL) ,Y1 MSEA
,,,,Y1MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,Creative Arts and Perfomance TMP,Y1MSE B
,,,,Y1 MSE D
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,-CO-CUR ELCs,Y2 SME A
,,,,Y2 SME B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y3 LE A
,,,,Y3 LE B
2,MANIRAGUHA Potien,maniraguhapotien@gmail.com,TMP-SET     ,Y1 MSE C
,,,PHYSICS,Y2 SME A
,,,,Y2 SME B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,Intergrated Science,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y3 ECLPE
,,,  MATH,Y3 LE A
,,,,Y3 LE B
3,NIRAGIRE Vestine,niragirev59@gmail.com,Enterpreneurship ,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,TMP-SSRE    ,Y1 SSLE A
4,NDORIMANA VEDASTE ,ndori25@gmail.com,Theories and Practice of Teaching and Learning (TPTL),Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,SET TMP,Y3 SME C
,,,,Y3 ECLPE
5,BUNANI Janvier,janvierbunani15@gmail.com,Kinyarwanda ,Y1 MSE A
,,,,Y1 ECDLPE B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,TMP Kinyarwanda,Y1 SSLE A
,,,,Y3 LE B
6,HATEGEKIMANA Theodore,theompe2@gmail.com,Geography ,Y3 SSE A
,,,,Y3 SSE B
,,,History,Y1 SSLE B
,,,,
,,,TMP-Social Studies,Y3 SSE B
,,,Social Studies,Y3 LE B
,,,,Y3 LE A
,,,Teaching Practice (TP),Y2 SSE B
7,KWIZERA Dahlia,kwidahlia@gmail.com,TMP SET,Y1 MSE A
,,,ICT,Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 LE A
,,,,Y3 LE B
,,,,Y3 ECLPE
,,,,Y3 SSE A
,,,,Y3 SSE B
8,Minani Jean Damascene ,mijedam@gmail.com,Foundations of Education (FOE),Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y2 LE A
,,,Pre-Primary Teaching Methods (TMP),Y1 ECDLPE A
,,,,Y3 ECLPE
,,, Teaching Practice (TP),Y2 ECLPE A
9,KAYITESI Jeanne ,kayitesij56@gmail.com,General and Religious Education,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,
,,,TMP French,Y3 LE A 
,,,,Y2 LE B
,,,TMP-Religious Education,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y3 ECLPE
,,,,Y3 SSE B
,,,TMP-Kinyarwanda,Y1 SSLE D
,,,,Y3 ECLPE
,,,,Y1 ECDLPE B
,,,,Y3 LE A
,,,Religious Education,Y2 SME B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y2 ECLPE A
,,,Teaching Practice,"Y2 LE A, Y2 ECLPE A"
,,,French,Y1 MSE C
,,,,Y1 MSE D
10,INGABIRE Sandrine ,ingabiresandrine21@gmail.com,physics ,Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,INT. SCIENCES ,Y2 LE A
,,,INT. SCIENCES ,Y2 LE B
11,Nishimwe Agathe,nishigathe2019@gmail.com,Biology,Y1 MSE A
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,INT.SCIENCE,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,INT.SCIENCE,Y3 ECLPE
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,SET TMP,Y1 ECDLPE A
,,,,Y1 ECDLPE B
12,Mbarubukeye Jean de la Croix ,mbarubujohn@gmail.com,French,Y1 SSLE A
,,,,Y2 LE A
,,,,Y2 LE B
,,,TMP-French,Y2 LE A
,,,Teaching Practice (TP),Y3 LE A
,,,,Y3 LE B
13,MUYOMBANO Bertin ,muyombanobertin@gmail.com,Literature,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,Kinyarwanda,Y2 SME A
,,,,Y2 SME B
,,,TMP-Kinyarwanda,Y2 ECDLPE B
,,,School Practice,Y3 LE B
,,,,Y3 ECLPE
14,NAYITURIKI Marie Claire ,nayiturikimclai12@gmail.com,General and Religious Education,Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,TMP-Social Studies,Y1 SSLE D
,,,Educational and Human Developmental Psychology ,Y1 MSE C
,,,,Y1 MSE D
,,,Religious Education,Y2 SSE A
,,,,Y2 SSE B
,,,,Y2 ECDLPE B
,,,,Y3 SSE A
,,,,Y3 SSE B
15,Innocent SIBONIYO ,innocentsiboniyo56@gmail.com,Foundation of Education,Y3 ECLPE
,,,,Y3 SSE B
,,,History,Y1 SSLE A
,,,TMP-Social Studies and Religious Education,Y1 SSLE A
,,,Social Studies,Y1 SSLE A
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y3 ECLPE
,,,,Y3 SME A
,,,,Y3 SME B
16,TUAKASHIKILA Edouard,edotuaka@66gmail.com,FRENCH,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y3 ECLPE
,,,TMP-French ,Y1 ECDLPE A & B
17,Nikuze Florence ,floreniku@gmail.com,Special Needs Education (SNE),Y2 SME B
,,,Creative Arts and Performance TMP (Crep TMP),Y1 MSE A
,,,,Y2 SSE A
,,,,Y3 SSE A
,,,Fine Arts,Y1 SSLE A
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 ECLPE 
,,,,Y3 SSE A
,,,,Y3 SSE B
18,NYIRAMASENGESHO Fabiola,meckyfabiola@gmail.com,Geography ,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,Creative Arts and Performance TMP,Y2 SSE B
19,Nyirandikubwayo Berthilde ,nyirandiberthilde@gmail.com ,Entrepreneurship ,Y2 SME A
,,,,Y2 SME B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,Teaching Practices,Y2 ECLPE B
,,,TMP religious,Y3 SRSE A
20, NDIKUMANA TITE,ndikumanatite@gmail.com,Biology,Y1 MSE B
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,SET TMP,Y1 MSE D
21,IRADUKUNDA ALICE,iradukundanellay@gmail.com,Mathematics,Y1 MSE A
,,,,Y1 MSE B
,,,,Y2 SSE B
,,,,Y3 ECDLPE
,,,Basic Mathematics,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,Mathematcs TMP,Y1 ECDLPE A
,,,,Y1 ECDLPE B
22,TUYISHIME Vital,tuyishimevital1@gmail.com,Physical Education,Y1 MSE A
23,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 LE A
,,,,Y3 LE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,,Y3 ECLPE
,,,Physical Education and Sport TMP,Y1 ECDLPE A
,,,,Y1 ECDLPE B
24,NSABUMUKIZA FLORENCE ,fnsabumukiza12@gmail.com,History,Y1 SSLE D
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,Teaching Practices (TP),Y2 SSE A
,,,TMP Social Studies,Y3 SSE A
25,Umutoni Olive,umutoniolive8@gmail.com,French,Y1 MSE A
,,,,Y1 MSE B
,,,,Y2 SSE A
,,,,Y2 MSE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,French TMP,Y3 LE B
26,MUKANYANDWI Rose,rosymuka@gmail.com,ICT,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,TMP,Y2 SME A
,,,,Y2 SME 
,,,,Y2 LE A
,,,,Y2 LE B
27,RUTAYISIRE Emmanuel,erutayisire@396gmail.com,Entrepreneurship,Y3 LE A
,,,,Y3 LE B
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 ECLPE
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,TMP religious ,Y1 SSLE B
28,NSENGUMUREMYI Innocent,innonsengarw10@gmail.com,Mathematics,Y1 MSE C
,,,,Y1 MSE D
,,,,Y3 MSE A
,,,,Y3 MSE B
,,,,Y3 MSE C
,,,Mathematics TMP,Y1 MSE B
29,NSENGIYUMVA Daniel,danielnsengiyumva372@gmail.com,Spcial Needs and Inclusive Education (SNIE),Y3 LE B
,,,Language and Literacy Development in ECD,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,Creative Arts and Performance TMP,Y1 SSLE A
,,,,Y1 SSLE B
,,,Crative Arts ,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
30,BIZIYAREMYE Viateur,viateurb91@gmail.com,Foundation of Education (FOE),Y3 LE A
,,,,Y3 LE B
,,,,Y2 LE B
,,,Teaching Methods and Practice (TMP),Y3 SME C
,,,,Y3 LE B
,,,Creative Arts and Performance TMP,Y1 ECDLPE A
,,,Mathematics TMP,Y1 MSE C
,,,,Y1 MSE D
31,BIGIRIMANA Juvenal,bjuvenal802@gmail.com,Foundation of Education (FOE),Y3 SSE A
,,,,Y3 SSE B
,,,,Y2 SME A
,,,Education and Human Developmental Psychology,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 MSE A
,,,,Y1 MSE B
,,,Teaching Practicum (TP),Y2 LE B
32,Karemera Jean Claude,jkaremerao7@gmail.com,Geography ,Y2 SSE A
,,,,Y2 SSE B
,,,History,Y1 SSLE A
,,,Social Studies,Y2 LE A
,,,,Y2 LE B
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y3 SME C
,,,Teaching Practicum (TP),Y2 SSE A
33,NZAMURAMBAHO Venant,nzamurambahov@gmail.com,English,Y3 ECLPE 
,,,,Y2 SME A
,,,,Y2 SME B
,,,Kiswahili,Y3 ECLPE
,,,,Y3 SRSE A
,,,,Y3 SRSE B
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,English Language Communication Skills (ELCs),Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
34,SHOKO Donald,donbshoko71@gmail.com,Professional Ethics for Teachers (PET),Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,English Language Communication Skills (ELCs),Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
35,NIYORUMURI Jean Sauveur ,jniyorumuri@gmail.com,Special Needs and Inclusive Education (SNIE),Y2 SME A
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 LE A
,,,,Y3 LE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,Educational and Human Developmental Psychology ,Y1 ECLPE A
,,,,Y1 ECLPE B
36,MUDENGE Celestin ,mudengec@gmail.com,Chemistry,Y2 SME A
,,,,Y2 SME B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 ECLPE
,,,TMP SET,Y3 SME A
,,,,Y3 SME B
,,,Mathematics TMP,Y3 SME A
,,,,Y3 SME B
37,NTIRENGANYA Jean Baptiste ,ntijean12@gmail.com,Kiswahili ,Y1 SSLE A
,,,,Y1 SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
38,Chinwa Dorcas,dorcaschinwa4@gmail.com,History ,Y1 SSLE D
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,Teaching Practicum,Y2 SSE A
,,,,Y3 SSE A
39,Seth Niyitegeka ,niyiseth01@gmail.com,Mathematics ,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,Mathemtics TMP,Y1 MSE A
,,,Teaching Practicum,Y2 SME A
40,HARERIMANA Athanasie,athanasieh@gmail.com,ENGLISH ,Y1 MSE A
,,,,Y1 MSE B
,,,,Y1 MSE C
,,,,Y1 MSE D
,,,,Y2 SSE A
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,Teaching Practicum (TP),Y2 SSE B
,,,,Y2 LE A
41,MANIKUZWE Sophie,manikuzwesoph@gmail.com,ECONOMICS ,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,Teaching Practicum (TP),Y2 SSE A 
42,HABINGABWA Baudouin,hababaudouin@gmail.com,English,Y1 ECLPE A
,,,,Y1 ECLPE B
,,,English TMP,Y2 LEA
,,,Literature,Y1 SSLE C
,,,,Y1 SSLE D
43,KABANZA Jean Damascène ,kabanza2356@gmail.com,English,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SME A
,,,,Y3 SME B
,,,,Y3 SME C
,,,Eng. Literature TMP,Y1 SSLE B
,,,English TMP,Y3 LE A
44,UWEMEYIMANA Evariste,euwemeyimana@gmail.com,Music,Y1 SSLE A
,,,,Y1SSLE B
,,,,Y1 SSLE C
,,,,Y1 SSLE D
,,,,Y1 ECDLPE A
,,,,Y1 ECDLPE B
,,,,Y2 SME A
,,,,Y2 SME B
,,,,Y2 LE A
,,,,Y2 LE B
,,,,Y2 ECLPE A
,,,,Y2 ECLPE B
,,,,Y2 SSE A
,,,,Y2 SSE B
,,,,Y3 SME A 
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y3 SSE A
,,,,Y3 SSE B
,,,,Y3 ECLPE
45,DORISI Caritas,dorisicaritas7@gmail.com,FOE,Y3 SME A 
,,,,Y3 SME B
,,,,Y3 SME C
,,,,Y2 SME B
,,,Teaching Practicum,Y2 SSE B
46,KUBWIMANA Jean Jonathan ,jonathankubwayo@gmail.com,English,Y2 LE A
,,,,Y2 LE B
,,,,Y3 LE A
,,,,Y3 LE B
,,,English TMP,Y1 SSLE"""

CLASS_ALIAS_MAP: Dict[str, List[str]] = {
    "Y1 ECDLPE A": ["1 ECDLPE A"],
    "Y1 ECDLPE B": ["1 ECLPE B"],
    "Y1 ECDLPE A & B": ["1 ECDLPE A", "1 ECLPE B"],
    "Y1 ECLPE A": ["1 ECDLPE A"],
    "Y1 ECLPE B": ["1 ECLPE B"],
    "Y1 MSE A": ["1 MSE A"],
    "Y1 MSEA": ["1 MSE A"],
    "Y1 MSE B": ["1 MSE B"],
    "Y1MSE B": ["1 MSE B"],
    "Y1 MSE C": ["1 SME C"],
    "Y1 MSE D": ["1 SME D"],
    "Y1 SSLE": ["1 SSLE A", "1 SSLE B", "1 SSLE C", "1 SSLE D"],
    "Y1 SSLE A": ["1 SSLE A"],
    "Y1 SSLE B": ["1 SSLE B"],
    "Y1SSLE B": ["1 SSLE B"],
    "Y1 SSLE C": ["1 SSLE C"],
    "Y1 SSLE D": ["1 SSLE D"],
    "Y2 ECDLPE B": ["2 ECLPE B"],
    "Y2 ECLPE A": ["2 ECLPE A"],
    "Y2 ECLPE B": ["2 ECLPE B"],
    "Y2 LE A": ["2 LE A"],
    "Y2 LEA": ["2 LE A"],
    "Y2 LE B": ["2 LE B"],
    "Y2 LE A, Y2 ECLPE A": ["2 LE A", "2 ECLPE A"],
    "Y2 MSE B": ["2 SME B"],
    "Y2 SME": ["2 SME A", "2 SME B"],
    "Y2 SME A": ["2 SME A"],
    "Y2 SME B": ["2 SME B"],
    "Y2 SSE A": ["2 SSE A"],
    "Y2 SSE B": ["2 SSE B"],
    "Y3 ECDLPE": ["3 ECLPE"],
    "Y3 ECLPE": ["3 ECLPE"],
    "Y3 LE A": ["3 LE A"],
    "Y3 LE B": ["3 LE (LE 3)"],
    "Y3 MSE A": ["3 SME A"],
    "Y3 MSE B": ["3 SME B"],
    "Y3 MSE C": ["3 SME C"],
    "Y3 SME A": ["3 SME A"],
    "Y3 SME B": ["3 SME B"],
    "Y3 SME C": ["3 SME C"],
    "Y3 SRSE A": ["3 SSE A"],
    "Y3 SRSE B": ["3 SSE B"],
    "Y3 SSE A": ["3 SSE A"],
    "Y3 SSE B": ["3 SSE B"],
}

SUBJECT_ALIAS_MAP: Dict[str, str] = {
    "-co-cur elcs": "ELCS",
    "english language communication skills (elcs)": "ELCS",
    "-professional ethics for teachers": "PET",
    "professional ethics for teachers (pet)": "PET",
    "-theories and practice of teaching and learning (tptl)": "TPTL",
    "theories and practice of teaching and learning (tptl)": "TPTL",
    "basic mathematics": "BASIC_MATH",
    "biology": "BIO",
    "chemistry": "CHEM",
    "crative arts": "CREATIVE_ARTS",
    "creative arts and perfomance tmp": "CREATIVE_ARTS_TMP",
    "creative arts and performance tmp": "CREATIVE_ARTS_TMP",
    "creative arts and performance tmp (crep tmp)": "CREATIVE_ARTS_TMP",
    "economics": "ECON",
    "english": "ENG",
    "education and human developmental psychology": "ED_PSYCH",
    "educational and human developmental psychology": "ED_PSYCH",
    "eng. literature tmp": "TMP_ENG",
    "english tmp": "TMP_ENG",
    "tmp_eng": "TMP_ENG",
    "enterpreneurship": "ENT",
    "entrepreneurship": "ENT",
    "foe": "FOE",
    "foundation of education": "FOE",
    "foundation of education (foe)": "FOE",
    "foundations of education (foe)": "FOE",
    "french": "FR",
    "french tmp": "TMP_FRE",
    "tmp french": "TMP_FRE",
    "tmp-french": "TMP_FRE",
    "fine arts": "CREP_FINE_ARTS",
    "music": "CREP_MUSIC",
    "general and religious education": "GRS",
    "geography": "GEO",
    "history": "HIST",
    "ict": "ICT",
    "int. sciences": "INT_SC",
    "int.science": "INT_SC",
    "intergrated science": "INT_SC",
    "kinyarwanda": "KINY",
    "kiswahili": "KISW",
    "language and literacy development in ecd": "LANG_ECD",
    "literature": "LIT_ENG",
    "math": "MATH",
    "mathematics": "MATH",
    "mathematcs tmp": "TMP_MATH",
    "mathematics tmp": "TMP_MATH",
    "mathemtics tmp": "TMP_MATH",
    "physics": "PHY",
    "physical education": "P_E",
    "physical education and sport tmp": "TMP_PES",
    "pre-primary teaching methods (tmp)": "TMP_PRE_PRIMARY",
    "religious education": "REL",
    "set tmp": "TMP_SET",
    "tmp set": "TMP_SET",
    "tmp-set": "TMP_SET",
    "school practice": "SP",
    "teaching practice": "SP",
    "teaching practice (tp)": "SP",
    "teaching practices": "SP",
    "teaching practices (tp)": "SP",
    "teaching practicum": "SP",
    "teaching practicum (tp)": "SP",
    "social studies": "SOS",
    "spcial needs and inclusive education (snie)": "SNIE",
    "special needs education (sne)": "SNIE",
    "special needs and inclusive education (snie)": "SNIE",
    "tmp": "TMP",
    "tmp kinyarwanda": "TMP_KINY",
    "tmp-kinyarwanda": "TMP_KINY",
    "tmp social studies": "TMP_SOS_REL",
    "tmp-social studies": "TMP_SOS_REL",
    "tmp-social studies and religious education": "TMP_SOS_REL",
    "tmp religious": "TMP_SOS_REL",
    "tmp-religious education": "TMP_SOS_REL",
    "tmp-ssre": "TMP_SOS_REL",
    "teaching methods and practice (tmp)": "TMP",
}


def parse_sheet() -> List[Dict]:
    teachers: List[Dict] = []
    cur_t: Optional[Dict] = None
    cur_subj: Optional[str] = None
    reader = csv.reader(io.StringIO(SHEET_CSV.strip()))
    for row in reader:
        if not row or (len(row) >= 1 and row[0].strip() == "No"):
            continue
        while len(row) < 5:
            row.append("")
        name = re.sub(r"\s+", " ", row[1].strip())
        email = row[2].strip()
        subj = re.sub(r"\s+", " ", row[3].strip())
        cls = re.sub(r"\s+", " ", row[4].strip())
        if not (name or email or subj or cls):
            continue
        if name:
            cur_t = {"name": name, "email": email, "items": []}
            teachers.append(cur_t)
            cur_subj = None
        if subj:
            cur_subj = subj
        if cls and cur_t is not None and cur_subj is not None:
            cur_t["items"].append((cur_subj, cls))
    return teachers


async def main():
    conn = await asyncpg.connect(DB_URL)
    ph = PasswordHasher()
    default_pw_hash = ph.hash("ChangeMe@2026")

    cls_rows = await conn.fetch("SELECT id, display_name FROM acad.classes")
    class_by_name = {r["display_name"].strip(): r["id"] for r in cls_rows}

    subj_rows = await conn.fetch("SELECT id, code FROM acad.subjects")
    subj_by_code = {r["code"].strip().upper(): r["id"] for r in subj_rows}

    teacher_role_id = await conn.fetchval("SELECT id FROM iam.roles WHERE code = 'TEACHER'")

    teachers = parse_sheet()
    print(f"Parsed {len(teachers)} teachers from sheet.", flush=True)

    unmapped_classes: Set[str] = set()
    unmapped_subjects: Set[str] = set()
    total_pairs = 0
    teacher_ids: List[uuid.UUID] = []
    all_target_rows: List[Tuple[uuid.UUID, int, int]] = []

    for t in teachers:
        full_name = t["name"]
        email = t["email"].strip()
        u_row = await conn.fetchrow(
            "SELECT id FROM iam.users WHERE LOWER(email) = LOWER($1) OR LOWER(full_name) = LOWER($2) LIMIT 1",
            email,
            full_name,
        )
        if u_row:
            uid = u_row["id"]
            await conn.execute(
                "UPDATE iam.users SET full_name = $1, email = $2, updated_at = NOW() WHERE id = $3",
                full_name,
                email,
                uid,
            )
        else:
            uid = uuid.uuid4()
            base_username = re.sub(r"[^a-z0-9]+", "_", full_name.lower()).strip("_")
            username = base_username
            suffix = 1
            while await conn.fetchval("SELECT 1 FROM iam.users WHERE username = $1", username):
                suffix += 1
                username = f"{base_username}_{suffix}"
            await conn.execute(
                """
                INSERT INTO iam.users (id, username, full_name, email, password_hash, is_active, must_change_password, created_at, updated_at)
                VALUES ($1, $2, $3, $4, $5, TRUE, TRUE, NOW(), NOW())
                """,
                uid,
                username,
                full_name,
                email,
                default_pw_hash,
            )

        await conn.execute(
            "INSERT INTO iam.user_roles (user_id, role_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
            uid,
            teacher_role_id,
        )

        tid = await conn.fetchval("SELECT id FROM people.teachers WHERE user_id = $1", uid)
        if not tid:
            tid = uuid.uuid4()
            await conn.execute(
                "INSERT INTO people.teachers (id, user_id, is_active) VALUES ($1, $2, TRUE)",
                tid,
                uid,
            )
        teacher_ids.append(tid)

        seen_t_pairs: Set[Tuple[int, int]] = set()
        for subj_raw, cls_raw in t["items"]:
            sc = SUBJECT_ALIAS_MAP.get(subj_raw.lower().strip())
            if not sc:
                unmapped_subjects.add(subj_raw)
                continue
            sid = subj_by_code.get(sc.upper())
            if not sid:
                sid = await conn.fetchval(
                    "INSERT INTO acad.subjects (code, name, category, is_active) VALUES ($1, $2, 'academic', TRUE) RETURNING id",
                    sc.upper(),
                    subj_raw.lstrip("- ").strip(),
                )
                subj_by_code[sc.upper()] = sid

            cnames = CLASS_ALIAS_MAP.get(cls_raw.strip())
            if not cnames:
                unmapped_classes.add(cls_raw)
                continue
            for cname in cnames:
                cid = class_by_name.get(cname)
                if not cid:
                    unmapped_classes.add(cname)
                    continue
                if (cid, sid) not in seen_t_pairs:
                    seen_t_pairs.add((cid, sid))
                    all_target_rows.append((tid, cid, sid))
                    total_pairs += 1

    # Diff existing assignments for these 45 teachers so linked assessments stay intact
    existing_rows = await conn.fetch(
        "SELECT id, teacher_id, class_id, subject_id FROM people.teacher_assignments WHERE teacher_id = ANY($1::uuid[])",
        teacher_ids,
    )
    target_set = set(all_target_rows)
    existing_map = {(r["teacher_id"], r["class_id"], r["subject_id"]): r["id"] for r in existing_rows}

    stale_ids = [aid for key, aid in existing_map.items() if key not in target_set]
    to_insert = [key for key in all_target_rows if key not in existing_map]

    kept_referenced = 0
    removed_count = 0
    if stale_ids:
        referenced = await conn.fetch(
            "SELECT DISTINCT teacher_assignment_id FROM assess.assessments WHERE teacher_assignment_id = ANY($1::uuid[])",
            stale_ids,
        )
        ref_set = {r["teacher_assignment_id"] for r in referenced}
        deletable_ids = [aid for aid in stale_ids if aid not in ref_set]
        kept_referenced = len(ref_set)
        removed_count = len(deletable_ids)
        if deletable_ids:
            await conn.execute(
                "DELETE FROM people.teacher_assignments WHERE id = ANY($1::uuid[])",
                deletable_ids,
            )
    if to_insert:
        await conn.executemany(
            "INSERT INTO people.teacher_assignments (id, teacher_id, class_id, subject_id) VALUES (gen_random_uuid(), $1, $2, $3)",
            to_insert,
        )

    print(f"Synced {total_pairs} exact teacher-class-subject assignments across {len(teacher_ids)} teachers.", flush=True)
    print(f"Kept matching: {len(existing_map) - len(stale_ids)}, Removed stale: {removed_count}, Kept (has assessments): {kept_referenced}, Inserted new: {len(to_insert)}", flush=True)
    print(f"Unmapped subjects: {sorted(unmapped_subjects)}", flush=True)
    print(f"Unmapped classes: {sorted(unmapped_classes)}", flush=True)
    await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
