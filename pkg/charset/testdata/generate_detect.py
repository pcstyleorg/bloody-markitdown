"""Writes detect.tsv: what charset_normalizer 3.5.3 answers for texts in the codecs people use.

    python pkg/charset/testdata/generate_detect.py

Each line has a name, how often the bytes repeat, the bytes in hexadecimal, the charset, and the
text, which repeats as often. The charset is not always the one the text was written in.
"""

import codecs
import pathlib

from charset_normalizer import from_bytes

TEXTS = {
    "English": "All human beings are born free and equal in dignity and rights. They are endowed with reason and conscience and should act towards one another in a spirit of brotherhood. “It’s a naïve café,” she said — £20, please.",
    "German": "Alle Menschen sind frei und gleich an Würde und Rechten geboren. Sie sind mit Vernunft und Gewissen begabt und sollen einander im Geiste der Brüderlichkeit begegnen. Größe, Übung, Ärger und Öl kosten 20 €.",
    "French": "Tous les êtres humains naissent libres et égaux en dignité et en droits. Ils sont doués de raison et de conscience et doivent agir les uns envers les autres dans un esprit de fraternité. L'été dernier, le garçon a mangé à Noël où il voulait.",
    "Dutch": "Alle mensen worden vrij en gelijk in waardigheid en rechten geboren. Zij zijn begiftigd met verstand en geweten, en behoren zich jegens elkander in een geest van broederschap te gedragen. Eén coöperatie, twee ideeën.",
    "Italian": "Tutti gli esseri umani nascono liberi ed eguali in dignità e diritti. Essi sono dotati di ragione e di coscienza e devono agire gli uni verso gli altri in spirito di fratellanza. Perché la città è così più bella?",
    "Polish": "Wszyscy ludzie rodzą się wolni i równi pod względem swej godności i swych praw. Są oni obdarzeni rozumem i sumieniem i powinni postępować wobec innych w duchu braterstwa. Zażółć gęślą jaźń, Łódź jest źródłem.",
    "Spanish": "Todos los seres humanos nacen libres e iguales en dignidad y derechos y, dotados como están de razón y conciencia, deben comportarse fraternalmente los unos con los otros. ¿Dónde está el niño? ¡Mañana será otro día!",
    "Portuguese": "Todos os seres humanos nascem livres e iguais em dignidade e em direitos. Dotados de razão e de consciência, devem agir uns para com os outros em espírito de fraternidade. A informação não está disponível até amanhã.",
    "Swedish": "Alla människor är födda fria och lika i värde och rättigheter. De är utrustade med förnuft och samvete och bör handla gentemot varandra i en anda av broderskap. Åsa åt räkor på ön.",
    "Norwegian": "Alle mennesker er født frie og med samme menneskeverd og menneskerettigheter. De er utstyrt med fornuft og samvittighet og bør handle mot hverandre i brorskapets ånd. Blåbær og rømme på bordet.",
    "Danish": "Alle mennesker er født frie og lige i værdighed og rettigheder. De er udstyret med fornuft og samvittighed, og de bør handle mod hverandre i en broderskabets ånd. Smørrebrød og æbler på øen.",
    "Finnish": "Kaikki ihmiset syntyvät vapaina ja tasavertaisina arvoltaan ja oikeuksiltaan. Heille on annettu järki ja omatunto, ja heidän on toimittava toisiaan kohtaan veljeyden hengessä. Hyvää yötä, äiti!",
    "Estonian": "Kõik inimesed sünnivad vabadena ja võrdsetena oma väärikuselt ja õigustelt. Neile on antud mõistus ja südametunnistus ja nende suhtumist üksteisesse peab kandma vendluse vaim. Öö on pikk.",
    "Lithuanian": "Visi žmonės gimsta laisvi ir lygūs savo orumu ir teisėmis. Jiems suteiktas protas ir sąžinė ir jie turi elgtis vienas kito atžvilgiu kaip broliai. Čia šilta, įdomu ir gražu.",
    "Czech": "Všichni lidé rodí se svobodní a sobě rovní co do důstojnosti a práv. Jsou nadáni rozumem a svědomím a mají spolu jednat v duchu bratrství. Příliš žluťoučký kůň úpěl ďábelské ódy.",
    "Slovak": "Všetci ľudia sa rodia slobodní a sebe rovní, čo sa týka ich dôstojnosti a práv. Sú obdarení rozumom a majú navzájom jednať v bratskom duchu. Kŕdeľ šťastných ďatľov učí koňa žrať kôru.",
    "Slovene": "Vsi ljudje se rodijo svobodni in imajo enako dostojanstvo in enake pravice. Obdarjeni so z razumom in vestjo in bi morali ravnati drug z drugim kakor bratje. Žaba čaka na šoferja.",
    "Croatian": "Sva ljudska bića rađaju se slobodna i jednaka u dostojanstvu i pravima. Ona su obdarena razumom i sviješću i trebaju jedna prema drugima postupati u duhu bratstva. Čovjek šeće džunglom.",
    "Hungarian": "Minden emberi lény szabadon születik és egyenlő méltósága és joga van. Az emberek, ésszel és lelkiismerettel bírván, egymással szemben testvéri szellemben kell hogy viseltessenek. Árvíztűrő tükörfúrógép.",
    "Romanian": "Toate ființele umane se nasc libere și egale în demnitate și în drepturi. Ele sunt înzestrate cu rațiune și conștiință și trebuie să se comporte unele față de altele în spiritul fraternității.",
    "Turkish": "Bütün insanlar hür, haysiyet ve haklar bakımından eşit doğarlar. Akıl ve vicdana sahiptirler ve birbirlerine karşı kardeşlik zihniyeti ile hareket etmelidirler. İstanbul'da yağmur yağıyor, çünkü güz geldi.",
    "Russian": "Все люди рождаются свободными и равными в своем достоинстве и правах. Они наделены разумом и совестью и должны поступать в отношении друг друга в духе братства. Съешь же ещё этих мягких французских булок.",
    "Ukrainian": "Всі люди народжуються вільними і рівними у своїй гідності та правах. Вони наділені розумом і совістю і повинні діяти у відношенні один до одного в дусі братерства. Їжак з'їв ґаву.",
    "Bulgarian": "Всички хора се раждат свободни и равни по достойнство и права. Те са надарени с разум и съвест и следва да се отнасят помежду си в дух на братство. Ютията гладеше дрехите.",
    "Serbian": "Сва људска бића рађају се слободна и једнака у достојанству и правима. Она су обдарена разумом и свешћу и треба једни према другима да поступају у духу братства. Џак је тежак.",
    "Kazakh": "Барлық адамдар тумысынан азат және қадір-қасиеті мен құқықтары тең болып дүниеге келеді. Адамдарға ақыл-парасат, ар-ождан берілген, сондықтан олар бір-бірімен туыстық қарым-қатынас жасаулары тиіс.",
    "Greek": "Όλοι οι άνθρωποι γεννιούνται ελεύθεροι και ίσοι στην αξιοπρέπεια και τα δικαιώματα. Είναι προικισμένοι με λογική και συνείδηση, και οφείλουν να συμπεριφέρονται μεταξύ τους με πνεύμα αδελφοσύνης. ΟΔΟΣ ΕΛΛΑΔΟΣ.",
    "Hebrew": "כל בני האדם נולדו בני חורין ושווים בערכם ובזכויותיהם. כולם חוננו בתבונה ובמצפון, לפיכך חובה עליהם לנהוג איש ברעהו ברוח של אחווה. שלום לכולם וברוכים הבאים.",
    "Arabic": "يولد جميع الناس أحرارا متساوين في الكرامة والحقوق. وقد وهبوا عقلا وضميرا وعليهم أن يعامل بعضهم بعضا بروح الإخاء. مرحبا بكم في موقعنا، كيف حالك اليوم؟",
    "Farsi": "تمام افراد بشر آزاد به دنیا می‌آیند و از لحاظ حیثیت و حقوق با هم برابرند. همه دارای عقل و وجدان هستند و باید نسبت به یکدیگر با روح برادری رفتار کنند. پنج گربه چاق ژاله.",
    "Hindi": "सभी मनुष्यों को गौरव और अधिकारों के मामले में जन्मजात स्वतन्त्रता और समानता प्राप्त है। उन्हें बुद्धि और अन्तरात्मा की देन प्राप्त है और परस्पर उन्हें भाईचारे के भाव से बर्ताव करना चाहिए।",
    "Tamil": "மனிதப் பிறிவியினர் சகலரும் சுதந்திரமாகவே பிறக்கின்றனர்; அவர்கள் மதிப்பிலும், உரிமைகளிலும் சமமானவர்கள், அவர்கள் நியாயத்தையும் மனச்சாட்சியையும் இயற்பண்பாகப் பெற்றவர்கள்.",
    "Thai": "มนุษย์ทั้งหลายเกิดมามีอิสระและเสมอภาคกันในเกียรติศักดิ์และสิทธิ ต่างมีเหตุผลและมโนธรรม และควรปฏิบัติต่อกันด้วยเจตนารมณ์แห่งภราดรภาพ สวัสดีครับ ราคา ๕๐ บาท",
    "Japanese": "すべての人間は、生まれながらにして自由であり、かつ、尊厳と権利とについて平等である。人間は、理性と良心とを授けられており、互いに同胞の精神をもって行動しなければならない。コンピュータのデータを入力してください。",
    "JapaneseHalfwidth": "ｱｲｳｴｵ ｶｷｸｹｺ ﾃﾞｰﾀ 入力 名前,年齢,住所 佐藤太郎,30,東京 三木英子,25,大阪 髙橋淳,35,名古屋",
    "ChineseSimplified": "人人生而自由，在尊严和权利上一律平等。他们赋有理性和良心，并应以兄弟关系的精神相对待。今天天气很好，我们去公园散步，然后在图书馆学习中文。",
    "ChineseTraditional": "人人生而自由，在尊嚴和權利上一律平等。他們賦有理性和良心，並應以兄弟關係的精神相對待。今天天氣很好，我們去公園散步，然後在圖書館學習中文。",
    "Korean": "모든 인간은 태어날 때부터 자유로우며 그 존엄과 권리에 있어 동등하다. 인간은 천부적으로 이성과 양심을 부여받았으며 서로 형제애의 정신으로 행동하여야 한다. 안녕하세요, 반갑습니다.",
    "Vietnamese": "Tất cả mọi người sinh ra đều được tự do và bình đẳng về nhân phẩm và quyền lợi. Mọi con người đều được tạo hoá ban cho lý trí và lương tâm và cần phải đối xử với nhau trong tình bằng hữu.",
}

NATIVE = """
English:cp1252 German:latin_1 French:cp1252 French:utf_8 French:cp850 French:mac_roman
Dutch:cp1252 Italian:latin_1 Polish:iso8859_2 Polish:cp1250 Spanish:cp1252 Portuguese:latin_1
Swedish:latin_1 Norwegian:cp865 Danish:iso8859_15 Finnish:latin_1 Estonian:iso8859_13
Lithuanian:cp1257 Czech:iso8859_2 Slovak:cp1250 Slovene:cp852 Croatian:cp1250 Hungarian:iso8859_2
Romanian:iso8859_16 Turkish:cp1254 Russian:cp1251 Russian:koi8_r Russian:cp866 Russian:utf_16_le
Ukrainian:koi8_u Bulgarian:iso8859_5 Serbian:cp855 Kazakh:ptcp154 Greek:iso8859_7 Greek:cp1253
Hebrew:cp1255 Arabic:cp1256 Arabic:iso8859_6 Farsi:utf_8 Hindi:utf_16 Tamil:utf_8 Thai:tis_620
Japanese:cp932 Japanese:euc_jp Japanese:iso2022_jp Japanese:utf_16_be JapaneseHalfwidth:cp932
ChineseSimplified:gb2312 ChineseSimplified:hz ChineseSimplified:gb18030 ChineseTraditional:big5
Korean:euc_kr Korean:johab Vietnamese:utf_8
"""

french, russian, japanese = (TEXTS[n] for n in ("French", "Russian", "Japanese"))
cases = []
for item in NATIVE.split():
    language, codec = item.split(":")
    cases.append((item, 1, TEXTS[language].encode(codec, "ignore")))
for item in ("French:cp1252", "Russian:koi8_r", "Greek:iso8859_7", "Japanese:cp932", "Japanese:utf_8", "ChineseTraditional:big5"):
    language, codec = item.split(":")
    cases.append((f"{item}, sampled", 20, TEXTS[language].encode(codec, "ignore")))
for name, data in {
    "one letter": b"\xe9",
    "one word": "café".encode("cp1252"),
    "a few letters": "Привет, мир".encode("cp1251"),
    "no text": bytes(range(256)),
    "escape": b"\x1b[31mred\x1b[0m",
    "UTF-8, cut": french.encode()[: french.encode().index("ê".encode()) + 1],
    "UTF-8, bad byte": russian.encode()[:60] + b"\xff" + russian.encode()[60:],
    "UTF-8 signature": russian.encode("utf_8_sig"),
    "UTF-8 signature alone": b"\xef\xbb\xbf",
    "UTF-16 signature": russian.encode("utf_16"),
    "UTF-32 signature": japanese.encode("utf_32"),
    "UTF-7 signature": ("\ufeff" + french).encode("utf_7"),
    "GB18030 signature": ("\ufeff" + japanese).encode("gb18030"),
    "declared": b'<meta charset="ISO-8859-2">' + TEXTS["Polish"].encode("iso8859_2"),
    "declared, mixed case": b"<?xml version='1.0' encoding='Windows-1251'?>" + russian.encode("cp1251"),
    "declared wrongly": b"# -*- coding: utf-8 -*- " + french.encode("cp1252"),
    "declared, not a text codec": b"charset=base64 " + french.encode("cp1252"),
    "declared twice": b"charset=nope charset=koi8-r " + russian.encode("koi8_r"),
    # Its UTF-16 text has the same hash as its Windows-31J text, so the original drops it.
    "equal hashes": b"x " * 1400 + b"5 \x80 ",
}.items():
    cases.append((name, 1, data))

lines = []
for name, repeat, data in cases:
    best = from_bytes(data * repeat).best()
    charset, text = ("None", "") if best is None else (codecs.lookup(best.encoding).name, str(best))
    unit = text[: len(text) // repeat]
    assert unit * repeat == text and "\t" not in unit or name == "no text", name
    lines.append(f"{name}\t{repeat}\t{data.hex()}\t{charset}\t{unit}")
    print(name, charset)
out = pathlib.Path(__file__).with_name("detect.tsv")
out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
