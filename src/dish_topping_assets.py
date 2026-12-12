"""Additional guest preview UI, layered after the base dish detail patch."""
import logging


TOPPING_HTML = r"""    <details id="dish-toppings" class="dish-extras" hidden>
      <summary><span>Топинги</span><strong id="dish-topping-summary"></strong></summary>
      <div id="dish-topping-options" class="dish-topping-options" role="group" aria-label="Выбор топинга"></div>
    </details>
    <p id="dish-topping-edit" class="dish-topping-edit" hidden></p>
"""

EXISTING_HTML = r"""    <details id="dish-existing" class="dish-extras" hidden>
      <summary><span>Уже в корзине</span><strong>Изменить</strong></summary>
      <div id="dish-existing-lines" class="dish-topping-options"></div>
    </details>
"""

TOPPING_CSS = r"""
/* Compact portrait sheet; leave 44px targets for real controls. */
#dish-dialog, .items .item-row[data-item-id] { user-select: none; -webkit-user-select: none; -webkit-tap-highlight-color: transparent; }
#dish-dialog button, #dish-dialog summary, .items .item-row button { -webkit-tap-highlight-color: transparent; }
.items .item-row[data-item-id] { cursor: pointer; }
.items .item-row:active { background: var(--surface-alt); }
#dish-dialog { padding-top: 21px; }
#dish-dialog::before { margin: -10px auto 10px; height: 3px; }
#dish-dialog .dish-section { line-height: 1.35; }
#dish-dialog h2 { font-size: clamp(22px,6.1vw,27px); }
#dish-dialog .detail-rule { margin: 10px 0; }
#dish-dialog #dish-description-heading { margin: 0 0 4px; font-size: 16px; }
#dish-dialog .dish-description { margin: 0 0 8px; font-size: 16px; line-height: 1.45; }
#dish-dialog .dish-options { margin: 8px 0; }
#dish-dialog .dish-options legend { font-size: 16px; margin-bottom: 6px; }
#dish-dialog .option-choice { min-height: 44px; padding: 7px 10px; }
#dish-dialog .dish-options>div { gap: 5px; }
#dish-dialog .dish-footer { margin: 7px 0 0; line-height: 1.4; }
#dish-dialog .dish-actions { margin-top: 8px; padding-top: 8px; padding-bottom: max(10px, var(--safe-bottom)); bottom: calc(-1 * max(20px, var(--safe-bottom))); }
#dish-dialog .dish-quantity { margin: 0 0 6px; }
#dish-dialog #dish-add { min-height: 46px; }
#dish-dialog .dish-actions .secondary-button { margin-top: 3px; }
.dish-extras { border: 1px solid var(--line); margin: 8px 0; background: var(--surface); border-radius: var(--radius-detail); }
.dish-extras summary { display: flex; align-items: center; gap: 8px; min-height: 48px; padding: 8px 11px; font-size: 16px; font-weight: 600; cursor: pointer; list-style: none; }
.dish-extras summary::-webkit-details-marker { display: none; }
.dish-extras summary strong { margin-left: auto; font-size: 15px; font-weight: 600; text-align: right; overflow-wrap: anywhere; color: var(--green); }
.dish-extras summary::after { content: ''; width: 7px; height: 7px; border-right: 1.5px solid var(--green); border-bottom: 1.5px solid var(--green); transform: rotate(45deg); margin: -4px 3px 0 2px; flex: none; }
.dish-extras[open] summary::after { transform: rotate(225deg); margin-top: 4px; }
.dish-topping-options { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px; padding: 1px 7px 7px; }
.dish-topping-choice { min-height: 44px; padding: 6px 8px; border: 1px solid var(--line); border-radius: 12px; background: var(--paper); text-align: left; font-size: 15px; line-height: 1.3; overflow-wrap: anywhere; }
.dish-topping-choice small { display: block; color: var(--green); font-size: 13px; }
.dish-topping-choice[aria-pressed=true] { border-color: var(--green); background: var(--surface-alt); font-weight: 650; }
.dish-topping-edit { font-size: 15px; color: var(--green); margin: 6px 0; }
/* Clip two panes to the list area, leaving the sticky header and rail in place. */
#catalog-view.menu-swipe-active > :is(#items,#catalog-hint,#category-footer) { visibility: hidden; }
.menu-swipe-overlay { position: fixed; z-index: 4; overflow: hidden; pointer-events: none; contain: paint; background: var(--paper); }
.menu-swipe-track { position: absolute; inset: 0; will-change: transform; }
.menu-swipe-overlay.is-settling .menu-swipe-track { transition: transform 190ms cubic-bezier(.22,.72,.24,1); }
.menu-swipe-pane { position: absolute; inset: 0; width: 100%; }
.menu-swipe-pane > .items { position: absolute; inset-inline: 0; }
.menu-swipe-label { display: block; position: absolute; z-index: 1; top: 4px; max-width: 90%; overflow-wrap: anywhere; text-align: center; padding: 5px 10px; border: 1px solid var(--line); border-radius: var(--radius-pill); color: var(--ink); background: var(--paper); font-size: 13px; font-weight: 650; }
.menu-swipe-neighbor[data-direction=left] .menu-swipe-label { right: 7px; }
.menu-swipe-neighbor[data-direction=right] .menu-swipe-label { left: 7px; }
@media (prefers-reduced-motion: reduce) { .menu-swipe-overlay.is-settling .menu-swipe-track { transition: none; } }

"""

REPLACEMENTS = (
    (r"""  function rankedMenuMatches(text) {
    const terms=[...new Set(menuSearchWords(text))];
    if(!terms.length)return [];
    const ranked=[];
    for(const entry of menuSearchIndex){
      let rank=0;
      for(const term of terms){
        let best=0;
        for(const [words,exact,prefix,fragment] of entry.fields){
          if(words.includes(term))best=Math.max(best,exact);
          else if(words.some(word=>word.startsWith(term)))best=Math.max(best,prefix);
          // Short infixes match unrelated endings (e.g. «ром» in «сыром»).
          else if(term.length>=4&&words.some(word=>word.includes(term)))best=Math.max(best,fragment);
        }
        if(!best){rank=0;break;}
        rank+=best;
      }
      if(rank)ranked.push({...entry,rank});
    }
    return ranked.sort((a,b)=>b.rank-a.rank);
  }
""", r"""  // The aliases augment the catalog; spelling and word forms work for new dishes too.
  const menuAliases=new Map();
  for(const [term,...forms] of [
    ['пиво','пивас','пивасик','пивасика','пивасикам','пивко','пивка','пивком','пивчанский','пивчик','beer'],
    ['картофель','картошка','картошечка','картошки','картошку','картошечку','картошкой'],
    ['курица','курочка','курочки','курочку','куриной','куриный','куриные','кура','курой','chicken'],
    ['бургеры','бургерок','бургерчик','бургерчика','burger','burgers'],
    ['шашлык','шашлычок','шашлычка','шашлычки','шашлычку'],
    ['салат','салатик','салатика','салатики','salad'],['суп','супчик','супчика','супчиком','soup'],
    ['сырники','сырнички','сырничков','сырничек'],['блинчики','блины','блинчик','блинчики'],
    ['овсяная','овсянка','овсянку','овсянкой'],['стейк','стейкчик','стейки','steak'],
    ['вино','винцо','винишко','винчика','wine'],['кофе','кофеек','кофейку','coffee'],
    ['чай','чаек','чайку','чайчик','tea'],['лимонад','лимонадик','lemonade'],
    ['коктейли','коктейль','коктейля','коктейлю','коктейлем','коктейле','коктейлей','коктейлями','коктейлях','коктель','коктели','кокйтейль','кокйтейли','коктейлиь','коктейльчик','коктейльчики','cocktail','cocktails'],
    ['мохито','mojito'],['латте','latte'],['капучино','cappuccino'],['чизкейк','cheesecake'],
    ['мороженое','мороженка','мороженку','мороженки'],['креветки','креветочки','креветочку','shrimp'],
    ['томаты','помидор','помидора','помидоры','помидорки','помидорчик'],
    ['завтраки','завтрак','позавтракать','breakfast'],['сладкое','десерт','десертик','десерты'],
    ['безалкогольный','безалкогольное','безалкогольные','безалк','безалка','безалко'],
    // Search aliases only: do not replace the menu's displayed names or ingredients.
    ['апероль','aperol'],['спритц','spritz','sprits'],['аперитиво','aperitivo'],
    ['лимончелло','limoncello'],['сарти','sarti'],['лонг','long'],['айленд','island'],
    ['маргарита','margarita','margaritas'],['тропическая','tropical'],['джулеп','julep'],
    ['мятный','мята','mint'],['негрони','negroni'],['сауэр','sour'],['бэзил','basil'],
    ['смэш','smash'],['дайкири','daiquiri'],['кловер','clover'],['клаб','club'],
    ['френч','french'],['джин','gin'],['тоник','tonic'],['арбуз','watermelon'],
    ['физз','fizz'],['фрозен','frozen'],['ром','rum'],['водка','vodka'],
    ['виски','whisky','whiskey'],['бурбон','бурбона','бурбоны','bourbon','bourbons'],['текила','tequila'],['ликер','liqueur'],
    ['коньяк','cognac'],['сидр','cider'],['шпатен','spaten'],['закапа','zacapa'],
    ['имбирь','ginger'],['облепиха','seabuckthorn'],
    ['малина','raspberry','raspberries'],['апельсин','orange'],['лимон','lemon'],
    ['манго','mango'],['цитрусовый','citrus'],['молочный','milk','milky'],
    ['вода','water'],['сок','juice'],['кола','cola','coke'],
    ['фанта','fanta'],['спрайт','sprite'],['айс','ice','iced'],
    ['скотч','scotch','скотча','скотчем','скотчу','скотче','scotches'],
    ['солодовый','malt'],['лагер','lager'],['пшеничный','wheat'],['вишня','cherry'],
    ['черника','blueberry'],['смородина','currant','blackcurrant'],['груша','pear'],['лайм','lime'],
    ['ревень','rhubarb'],['ваниль','vanilla'],['карамель','caramel'],['ананас','pineapple'],
    ['мед','honey'],['сироп','syrup'],['содовая','soda'],['сливки','cream'],['чабрец','thyme','тимьян'],
    ['пармезан','parmesan'],['бекон','bacon'],['сметана','sourcream'],
    ['эспрессо','espresso'],['американо','americano'],['какао','cocoa'],
    ['глинтвейн','gluhwein','gluehwein'],['раф','raf'],
    ['яйцо','яйца','яиц','egg','eggs'],['бенедикт','benedict'],['омлет','omelet','omelette'],
    ['скрембл','scrambled','scramble'],['пашот','poached'],['блинчики','pancake','pancakes','crepe','crepes'],
    ['овсяная','oatmeal','porridge'],['греча','гречка','buckwheat'],
    ['чеснок','garlic'],['шакшука','shakshuka'],['сырники','syrnik','syrniki','sirniki'],
    ['картофель','potato','potatoes'],['фри','fries'],['батат','sweetpotato'],
    ['томаты','tomato','tomatoes'],['рыба','fish'],['форель','форели','trout'],
    ['тунец','тунца','tuna'],['треска','трески','cod'],['дорадо','dorado'],
    ['краб','краба','crab'],['креветки','prawn','prawns','shrimps'],
    ['темпура','tempura'],['ростбиф','roastbeef'],['тар','тартар','tartare'],
    ['брускетты','bruschetta'],['паштет','pate'],['печень','печени','liver'],
    ['сельдь','herring'],['овощи','овощей','vegetable','vegetables'],
    ['баклажаны','баклажанами','eggplant','aubergine'],['грибы','mushroom','mushrooms'],
    ['говядина','говядиной','beef'],['телятина','телятиной','veal'],
    ['свинина','свиной','pork'],['индейка','индейки','turkey'],
    ['шашлык','shashlik','kebab','skewer','skewers'],['гриль','grill','grilled'],
    ['наггетсы','nuggets'],['пельмени','dumpling','dumplings'],
    ['макарошки','macaroni'],['сыр','сыра','сыром','cheese'],['паста','pasta'],
    ['вок','wok'],['шаверма','shawarma','shaurma'],['карбонара','carbonara'],
    ['бефстроганов','stroganoff'],['гаспачо','gazpacho'],['окрошка','okroshka'],
    ['бульон','broth'],['хлеб','bread'],['пирог','pie'],['соус','sauce'],
    ['тирамису','tiramisu'],['мильфей','millefeuille'],['сорбеты','sorbet'],
    ['сладкое','dessert','desserts'],['закуски','appetizer','appetizers','starter','starters'],
    ['безалкогольный','mocktail','mocktails','alcoholfree','nonalcoholic'],
  ]) for(const word of [term,...forms])menuAliases.set(word,term);
  const menuLatinPhrases=[
    ['long island iced tea','лонг айленд'],['new york sour','нью йорк сауэр'],
    ['mint julep','мятный джулеп'],['sarti rosa','сарти'],['french fries','картофель фри'],
    ['sweet potato','батат'],['mashed potatoes','картофель пюре'],
    ['ice cream','мороженое'],['milk shake','молочный коктейль'],['milkshake','молочный коктейль'],
    ['mulled wine','глинтвейн'],['flat white','флэт уайт'],['red bull','ред булл'],
    ['sea buckthorn','облепиха'],['roast beef','ростбиф'],['tuna tartare','тунец тар'],
    ['jack daniel s','джек дэниэлс'],['jack daniels','джек дэниэлс'],['jack daniel','джек дэниэлс'],
    ['джек дениелс','джек дэниэлс'],['джек дэниелс','джек дэниэлс'],['monkey shoulder','манки шолдер'],
    ['filet mignon','филе миньон'],['fillet mignon','филе миньон'],
    ['non alcoholic','безалкогольный'],['alcohol free','безалкогольный'],
    ['coca cola','кола'],['mille feuille','мильфей'],['black currant','смородина'],
    ['blackcurrant','смородина'],
  ].map(([name,value])=>[new RegExp('(^| )'+name+'(?= |$)','g'),value]);
  const menuRussianLatin={
    а:'a',б:'b',в:'v',г:'g',д:'d',е:'e',ж:'zh',з:'z',и:'i',й:'y',к:'k',л:'l',
    м:'m',н:'n',о:'o',п:'p',р:'r',с:'s',т:'t',у:'u',ф:'f',х:'kh',ц:'ts',ч:'ch',
    ш:'sh',щ:'shch',ъ:'',ы:'y',ь:'',э:'e',ю:'yu',я:'ya',
  };
  const menuLatinName=word=>word.replace(/[а-я]/g,letter=>menuRussianLatin[letter]);
  const menuSearchStop=new Set(['с','со','в','на','и','из','для','по','к','за','with','and','of','the','a']);
  const menuSearchEnd=/(?:иями|ями|ами|ого|его|ому|ему|ыми|ими|ой|ей|ом|ем|ам|ям|ах|ях|ов|ев|ые|ие|ый|ий|ая|яя|ое|ее|ую|юю|а|я|ы|и|у|ю|е|о)$/u;
  function menuWordStem(word){
    if(word.length<=3||!/[а-я]$/u.test(word))return word;
    const base=word.replace(menuSearchEnd,'');
    return base.length>=3?base:word;
  }
  function menuEditDistance(a,b){
    let before=null,prev=Array.from({length:b.length+1},(_,i)=>i);
    for(let i=1;i<=a.length;i++){
      const row=[i];
      for(let j=1;j<=b.length;j++){
        row[j]=Math.min(row[j-1]+1,prev[j]+1,prev[j-1]+Number(a[i-1]!==b[j-1]));
        if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])row[j]=Math.min(row[j],before[j-2]+1);
      }
      before=prev;prev=row;
    }
    return prev[b.length];
  }
  function menuWordScore(term,word,stem,alias){
    if(word===term)return 120;
    const mapped=menuAliases.get(word);
    if((alias||mapped)&&(alias||term)===(mapped||word))return 100;
    if((alias||mapped)&&menuWordStem(alias||term)===menuWordStem(mapped||word))return 96;
    if(term.length>=3&&word.length>=3&&stem===menuWordStem(word))return 94;
    if(term.length>=4&&/^[a-z]+$/u.test(term)&&/^[а-я]+$/u.test(word)&&menuLatinName(word)===term)return 91;
    if(term.length>=2&&word.startsWith(term))return 84;
    if(term.length<4||word.length<4||term.length>40||word.length>40||/[0-9]/u.test(term+word))return 0;
    const maxDistance=term.length>=8&&word.length>=8&&term[0]===word[0]?2:1;
    if(Math.abs(term.length-word.length)>maxDistance||(term.length===4&&term[0]!==word[0]))return 0;
    const distance=menuEditDistance(term,word);
    return distance<=maxDistance?48-9*distance:0;
  }
  // English names and product types checked against the public SunPark menu.
  // Titles and options from the catalog remain the source of truth for display.
  const currentMenuLabels={
    "breakfast":{"Пышные блинчики":"fluffy pancakes","Сырники":"syrniki cottage cheese pancakes","Омлет / яичница / скрембл / пашот":"omelette fried eggs scrambled eggs poached eggs","Овсяная каша":"oatmeal porridge","Яйцо Бенедикт":"eggs benedict","Зеленая греча с яйцом пашот":"green buckwheat with poached egg","Шакшука":"shakshuka"},
    "kids":{"Куриный супчик":"chicken soup","Макарошки с сыром":"macaroni and cheese mac and cheese","Мини-бургер":"mini burger slider","Куриная котлетка-эскимо":"chicken cutlet chicken patty","Мини-пельмени":"mini pelmeni dumplings","Куриные наггетсы":"chicken nuggets"},
    "snacks":{"Брускетты с ростбифом":"roast beef bruschetta","Брускетты с томлёной свининой":"slow cooked pork bruschetta","Брускетты с томатами":"tomato bruschetta","Брускетты с форелью слабой соли":"lightly salted trout bruschetta","Овощные оладьи":"vegetable fritters","Хрустящие ржаные гренки":"crunchy rye croutons rye toast","Батат фри":"sweet potato fries","Тар-тар из тунца":"tuna tartare","Креветки темпура":"shrimp tempura prawn tempura","Паштет из куриной печени":"chicken liver pate","Сельдь":"herring","Винная тарелка":"wine pairing platter","Тарелка свежих овощей и зелени":"fresh vegetable and herb platter","Пирог с говяжьими щечками":"beef cheek pie"},
    "salads":{"Овощной салат с маслом или сметаной":"vegetable salad oil sour cream","Микс-салат с крабом":"mixed crab salad","Салат с хрустящими баклажанами":"crispy eggplant salad aubergine","Микс-салат с телятиной":"veal salad","Микс-салат со свежеобжаренным тунцом":"seared tuna salad","Микс-салат с куриной печенью":"chicken liver salad"},
    "soups":{"Грибной крем-суп капучино":"creamy mushroom soup cappuccino","Тыквенный крем-суп":"pumpkin cream soup","Борщ":"borscht beetroot soup","Уха из форели и трески":"trout cod fish soup ukha","Крабовый сливочный суп":"creamy crab soup","Бульон":"broth stock"},
    "hot":{"Щучьи котлеты":"pike fish cakes","Татаки из тунца":"tuna tataki","Бифштекс из говядины":"beef steak","Филе миньон":"filet mignon fillet mignon","Говяжьи щёчки":"beef cheeks","Бефстроганов из телятины":"veal stroganoff","Паста с говядиной":"beef pasta","Карбонара":"carbonara","Камчатский краб":"king crab kamchatka"},
    "grill":{"Тигровые креветки гриль":"grilled tiger prawns grilled shrimp","Стейк из форели":"trout steak","Шашлык из свиной шеи":"pork neck kebab shashlik skewers","Шашлык из куриного бедра":"chicken thigh kebab shashlik skewers","Шашлык из грудки индейки":"turkey breast kebab shashlik skewers","Дорадо":"sea bream dorado"},
    "sides":{"Картофель фри":"french fries chips","Картофель по-деревенски":"potato wedges country style potatoes","Овощи гриль":"grilled vegetables","Зеленая греча с шампиньонами":"green buckwheat mushrooms","Картофельное пюре":"mashed potatoes","Соус на выбор":"choice of sauce","Корзинка домашнего хлеба":"homemade bread basket"},
    "wok":{"Вок с курой и овощами":"chicken vegetable wok stir fry","Вок с телятиной и овощами":"veal vegetable wok stir fry","Вок с креветками и овощами":"shrimp prawn vegetable wok stir fry"},
    "street_food":{"Шаверма с крабом":"crab shawarma wrap","Шаверма с курой":"chicken shawarma wrap","Шаверма с телятиной":"veal shawarma wrap","Шаверма с креветками":"shrimp prawn shawarma wrap"},
    "desserts":{"Сырники":"syrniki cottage cheese pancakes","Чизкейк":"cheesecake","Домашнее мороженое и сорбеты":"homemade ice cream sorbet"},
    "hot_drinks":{"Эспрессо":"espresso","Американо":"americano","Капучино":"cappuccino","Раф-кофе":"raf coffee","Капучино Гранде":"large cappuccino grande","Айс Латте":"iced latte","Латте":"latte","Кофе «Бамбл»":"bumble coffee","Флэт уайт":"flat white","Кофе «Бамбл» со свежевыжатым соком":"bumble coffee fresh juice","Какао":"cocoa hot chocolate","Чай в чайнике в ассортименте":"pot of tea assorted teas","Чай пряный с малиной":"spiced raspberry tea","Чай имбирь-облепиха":"ginger sea buckthorn tea","Чай груша-лемонграсс":"pear lemongrass tea","Глинтвейн классический":"classic mulled wine","Глинтвейн апельсиновый":"orange mulled wine","Глинтвейн малиновый":"raspberry mulled wine","Глинтвейн безалкогольный":"non alcoholic mulled wine","Топпинги":"toppings add ons extras"},
    "cold_drinks":{"Вода Sunpark":"sunpark water","Вода Sunpark в стекле":"sunpark glass bottle water","Кола, Фанта, Спрайт":"cola fanta sprite soft drinks","Тоник Рокет":"rocket tonic water","Ред Булл":"red bull energy drink","Сок в ассортименте":"assorted juice","Свежевыжатый сок":"freshly squeezed juice","Морс":"mors berry fruit drink","Молочный коктейль":"milkshake milk shake","Айс-ти":"iced tea","Фрозен мохито":"frozen mojito","Лимонад цитрусовый":"citrus lemonade","Лимонад малина-мята":"raspberry mint lemonade","Лимонад облепиха-апельсин":"sea buckthorn orange lemonade","Лимонад драконий фрукт-манго":"dragon fruit mango lemonade"},
    "beer":{"Амбер Вейс":"amber weiss wheat beer","Шпатен":"spaten lager helles","Аббе Брюн":"abbe brune dark ale","Бюльви Рустик п/сух":"bulevie rustic semi dry apple cider","Эль Капулько / Эль Капулько б/а":"el capulco lager non alcoholic","Аббе Крик":"abbe kriek cherry ale"},
    "cocktails":{"Апероль Спритц":"aperol spritz","Аперитиво Спритц":"aperitivo spritz legaro","Лимончелло Спритц":"limoncello spritz","Сарти Спритц":"sarti spritz","Лонг Айленд":"long island iced tea","Тропическая маргарита":"tropical margarita","Мятный Джулеп":"mint julep","Мохито":"mojito","Негрони":"negroni","Нью-Йорк сауэр":"new york sour","Солнечный цветок":"sunflower sunny flower","Бэзил смэш":"basil smash","Дайкири черная смородина":"blackcurrant daiquiri black currant","Чилл":"chill","Кловер клаб":"clover club","Девятка":"the nine cocktail","Френч 75":"french 75","Джин-Тоник":"gin tonic gin and tonic","Джин-Арбуз":"gin watermelon","🆕 Подснежник":"snowdrop","🆕 Лимонный пирог":"lemon pie","🆕 Малина-манго физз":"raspberry mango fizz"},
    "strong":{"Водка Царская":"czars original czar vodka tsarskaya","Водка Чайковский":"tchaikovsky vodka","Водка Шмидт Суприм":"schmidt supreme vodka","Водка Шмидт Клюква":"schmidt cranberry vodka","Виски Джек Дэниэлс":"jack daniels whiskey tennessee бурбон bourbon","Виски Манки Шолдер":"monkey shoulder scotch whisky blended malt speyside скотч шотландский виски купаж солодовый манки манкишолдер","Джин Барристер Бартендерс Эдишн":"barrister b47 bartenders edition gin","Джин Норминдия":"normindia gin","Джин Норминдия Апельсин":"normindia orange gin","Ром Вьехо де Кальдас Робле Бланко":"viejo de caldas roble blanco rum","Ром Вьехо де Кальдас 3 года":"viejo de caldas 3 years old rum","Ром Закапа 23":"zacapa 23 rum","Текила Ранчо Алегре Бланко":"rancho alegre blanco tequila","Ликер Ягермайстер":"jagermeister jaegermeister jägermeister herbal liqueur егер ягер","Коньяк Моне ВС":"monnet vs cognac","Коньяк Франсуа де Мартиньяк ВСОП":"francois de martignac vsop cognac","Домашние настойки":"homemade infusions house tinctures"},
    "wine":{"Каза Дефра Пино Гриджио делле Венецие":"Casa Defra Pinot Grigio Delle Venezie DOC white wine","Лонгитуд Совиньон Блан":"Longitud Sauvignon Blanc white wine","Мисти Клифф Совиньон Блан":"Misty Cliff Sauvignon Blanc white wine","Праймар Виньо Верде":"Praiamar Vinho Verde white wine","Калеу Шардоне Мендоса Лос Арольдос":"Kaleu Chardonnay Mendoza Los Haroldos white wine","Санта Каролина Резерва Розе":"Santa Carolina Reserva Rose rose wine","Берккёнихь Цвайгельт Розе":"Bergkonig Zweigelt Rose rose wine","Комт де Шамбери Розовое Брют":"Comte de Chamberi Rose Sec sparkling wine","Комт де Шамбери Брют":"Comte de Chamberi Brut sparkling wine","Паттини Просекко ДОК":"Pattini Prosecco DOC sparkling wine","Гранд Кюве 1531 де Эмери Креман де Лиму":"Grande Cuvee 1531 de Aimery, Cremant de Limoux Blanc sparkling wine","Санта Каролина Резерва Карменер":"Santa Carolina Reserva Carmenere red wine","Алла Мода Негроамаро Апулия":"Alla Moda Negroamaro Puglia IGT red wine","Сан Тельмо Мальбек":"San Telmo Malbec red wine","Вьехо Марчанте Темпранильо":"Viejo Marchante Tempranillo red wine","Ла Гота Пино Нуар":"La Gota Pinot Noir red wine"},
  };
  const reviewedMenuLabels=new Map(Object.entries(currentMenuLabels).map(([key,items])=>[
    key,new Map(Object.entries(items).map(([name,label])=>[menuSearchWords(name).join(' '),menuSearchWords(menuFoldLatin(label))]))
  ]));
  const menuCategoryLabels={
    breakfast:'breakfast breakfasts brunch',kids:'kids children kids menu',
    snacks:'snacks starters appetizers',salads:'salad salads',soups:'soup soups',
    hot:'mains main dishes',grill:'grill grilled barbecue bbq',sides:'side sides side dishes',
    wok:'wok stir fry',street_food:'street food',desserts:'dessert desserts sweets',
    hot_drinks:'hot drinks beverages',cold_drinks:'cold drinks beverages soft drinks',
    beer:'beer cider',cocktails:'cocktail cocktails mixed drinks',wine:'wine wines',
    strong:'spirits hard liquor крепкий алкоголь',
  };
  function menuFoldLatin(text){
    return String(text??'').replace(/\p{Script=Latin}\p{M}*/gu,part=>part.normalize('NFD').replace(/\p{M}/gu,''));
  }
  function menuProductAliases(category,item){
    const name=menuSearchWords(item.name).join(' ');
    return reviewedMenuLabels.get(category.key)?.get(name)||[];
  }
  function menuCategoryWords(category,item){
    const title=category.title+' '+(item.section||'')+' '+(menuCategoryLabels[category.key]||'');
    const wineTypes={белое:'white',красное:'red',розовое:'rose',игристое:'sparkling'};
    const wineType=category.key==='wine'?wineTypes[menuSearchWords(item.section).join(' ')]:'';
    return [...new Set(menuSearchWords(title+' '+(wineType||'')))];
  }
  function rankedMenuMatches(text) {
    let normalized=menuSearchWords(menuFoldLatin(text)).join(' ');
    for(const [phrase,value] of menuLatinPhrases)normalized=normalized.replace(phrase,'$1'+value);
    const words=[...new Set(menuSearchWords(normalized))];
    if(!words.length)return [];
    const meaningful=words.filter(word=>!menuSearchStop.has(word));
    const terms=meaningful.length?meaningful:words;
    // A drink type is a category request, not a misspelling of a product name.
    // Keep the entire bar category together, then related drinks elsewhere.
    if(terms.length===1&&menuAliases.get(terms[0])==='коктейли'){
      const main=[], related=[];
      for(const entry of menuSearchIndex){
        if(entry.cat.key==='cocktails'){main.push(entry);continue;}
        const name=menuSearchWords(entry.item.name);
        const namedCocktail=name.some(word=>menuAliases.get(word)==='коктейли');
        const frozenMojito=entry.cat.key==='cold_drinks'&&name.includes('фрозен')&&name.includes('мохито');
        if(namedCocktail||frozenMojito)related.push(entry);
      }
      if(main.length||related.length)return [...main,...related];
    }
    // Cache scores across positions; category and ingredient words often repeat.
    const scores=terms.map(term=>{
      const cache=new Map(),stem=menuWordStem(term),alias=menuAliases.get(term);
      return word=>{
        if(!cache.has(word))cache.set(word,menuWordScore(term,word,stem,alias));
        return cache.get(word);
      };
    });
    const ranked=[];
    const canonical=seq=>seq.filter(w=>!menuSearchStop.has(w)).map(w=>menuAliases.get(w)||w).join(' ');
    const exactName=canonical(terms);
    for(const entry of menuSearchIndex){
      let rank=0,misses=0;
      for(const score of scores){
        let best=0,quality=0;
        for(const [tokens,boost] of entry.fields){
          for(const word of tokens){
            const match=score(word);
            if(match&&match+boost>best){best=match+boost;quality=match;}
          }
        }
        if(!best){rank=0;break;}
        if(quality<48)misses++;
        rank+=best;
      }
      if(rank)ranked.push({...entry,rank:rank+(canonical(entry.fields[0][0])===exactName?60:0),misses});
    }
    // Only fall back to typos if no complete non-fuzzy match can satisfy the query.
    const minimum=ranked.reduce((n,entry)=>Math.min(n,entry.misses),scores.length);
    return ranked.filter(entry=>entry.misses===minimum).sort((a,b)=>b.rank-a.rank);
  }
""", 1),
    (r"""        menuSearchIndex.push({item,cat:category,fields:[
          [menuSearchWords(item.name),100,52,16],
          [menuSearchWords(item.description),80,42,10],
          [menuSearchWords(category.title+' '+(item.section||'')),65,28,5],
        ]});""", r"""        menuSearchIndex.push({item,cat:category,fields:[
          [menuSearchWords(menuFoldLatin(item.name)),27],
          [menuProductAliases(category,item),23],
          [menuSearchWords((item.options||[]).map(option=>option.label||'').join(' ')),18],
          [menuSearchWords(menuFoldLatin(item.description)),13],
          [menuSearchWords((item.toppings||[]).map(topping=>topping.label||'').join(' ')),10],
          [menuCategoryWords(category,item),5],
        ]});""", 1),
    (r"""  function applyMenu(data) {
    catalog.groups = data.groups;""", r"""  function applyMenu(data) {
    const seasonal=/сезонн|halloween|х[эе]ллоуин/i;
    const groups=data.groups.filter(group=>!seasonal.test(group.title));
    const visible=new Set(groups.flatMap(group=>group.keys));
    const categories=data.categories.filter(cat=>visible.has(cat.key)
      && !['halloween','seasonal','season'].includes(cat.key)&&!seasonal.test(cat.title));
    const keys=new Set(categories.map(cat=>cat.key));
    data={...data,categories,groups:groups.map(group=>({...group,keys:group.keys.filter(key=>keys.has(key))})).filter(group=>group.keys.length)};
    catalog.groups = data.groups;""", 1),
    (r"""function updateMenuQuantities() {""", r"""function updateMenuQuantities(target=$('items')) {""", 1),
    (r"""for(const row of $('items').querySelectorAll('.item-row[data-item-id]'))""", r"""for(const row of target.querySelectorAll('.item-row[data-item-id]'))""", 1),
    (r"""    $('status').textContent='';$('items').replaceChildren();let section='';""", r"""    $('status').textContent='';
    const target=$('items');target.replaceChildren();fillMenuRows(target,list,!!query);
    updateMenuQuantities();updateBackButton();
  }

  function fillMenuRows(target,list,searching) {
    let section='';""", 1),
    (r"""      const next=query?cat.title:item.section;if(next&&next!==section)$('items').append(node('h3','subsection',next));section=next;""", r"""      const next=searching?cat.title:item.section;if(next&&next!==section)target.append(node('h3','subsection',next));section=next;""", 1),
    (r"""$('items').append(row);
    }
    updateMenuQuantities();updateBackButton();
  }""", r"""target.append(row);
    }
  }""", 1),
    (r"""  $('search').addEventListener('input',e=>{""", r"""
  // Drag the actual list out and render the adjacent category before release.
  // The clone is inert, so a gesture can never open a dish or change a quantity.
  function setupMenuSwipe() {
    const menu=$('menu-view'), view=$('catalog-view'), items=$('items');
    const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
    let gesture=null, settling=null, blockTouchClick=false;
    const enabled=()=>appView==='menu'&&!menu.hidden&&!$('menu-hub').hidden&&!query&&
      document.activeElement!==$('search')&&!document.querySelector('dialog[open]');
    const stable=g=>enabled()&&g.cat===categoryKey&&g.group===groupIndex;
    function cleanup(g){
      g.layer?.remove();
      view.classList.remove('menu-swipe-active');
      if(settling===g)settling=null;
    }
    function initScene(g){
      if(g.layer)return true;
      const rect=items.getBoundingClientRect(), scroll=appScroll.getBoundingClientRect();
      const rail=$('categories').getBoundingClientRect(), header=menu.querySelector('.menu-topline')?.getBoundingClientRect();
      const top=Math.max(rect.top,scroll.top,rail.bottom,header?.bottom||0);
      if(rect.width<100||scroll.bottom-top<40)return false;
      const layer=node('div','menu-swipe-overlay'), track=node('div','menu-swipe-track');
      layer.inert=true;layer.setAttribute('aria-hidden','true');
      Object.assign(layer.style,{left:rect.left+'px',top:top+'px',width:rect.width+'px',height:(scroll.bottom-top)+'px'});
      const active=node('div','menu-swipe-pane'), copy=items.cloneNode(true);
      copy.removeAttribute('id');copy.className='items';
      copy.style.top=(rect.top-top)+'px';active.append(copy);track.append(active);layer.append(track);
      g.width=rect.width;g.travel=rect.width+10;g.layer=layer;g.track=track;
      g.nextTop=Math.max(0,pageScrollTop()+Math.min(0,rect.top-top));
      menu.append(layer);view.classList.add('menu-swipe-active');
      return true;
    }
    function adjacent(g,dir){
      if(g.dir===dir)return;
      g.dir=dir;
      g.neighbor?.remove();g.neighbor=null;g.next=null;
      const keys=Array.from($('categories').querySelectorAll('button[data-category]'),b=>b.dataset.category);
      const index=keys.indexOf(g.cat);
      const key=index>=0?keys[index+dir]:null;
      const category=key?catalog.categories.find(c=>c.key===key):null;
      if(!category)return;
      const pane=node('div','menu-swipe-pane menu-swipe-neighbor'), list=node('div','items');
      pane.style.left=(dir*g.travel)+'px';pane.dataset.direction=dir<0?'left':'right';
      fillMenuRows(list,category.items.map(item=>({item,cat:category})),false);
      updateMenuQuantities(list);
      if(!list.children.length)list.append(node('p','catalog-hint','В этом разделе пока нет блюд.'));
      pane.append(list,node('span','menu-swipe-label',category.title));
      g.track.append(pane);g.neighbor=pane;g.next=key;
    }
    const position=(g,x)=>{g.track.style.transform='translate3d('+x+'px,0,0)';};
    function drag(g,dx){
      if(!initScene(g))return;
      adjacent(g,dx<0?1:-1);
      const offset=g.next?Math.max(-g.travel,Math.min(g.travel,dx)):Math.sign(dx)*Math.min(30,Math.abs(dx)*.24);
      position(g,offset);
    }
    function settle(g,commit){
      if(!g.layer)return;
      settling=g;
      const finish=()=>{
        if(settling!==g)return;
        if(commit&&stable(g)&&g.next){
          categoryKey=g.next;
          renderHub();
          scrollPage(g.nextTop);
        }
        cleanup(g);
      };
      if(reduced.matches){finish();return;}
      // Read the drag position before applying the release transition.
      g.track.getBoundingClientRect();
      g.layer.classList.add('is-settling');
      g.track.addEventListener('transitionend',event=>{
        if(event.target===g.track&&event.propertyName==='transform')finish();
      });
      position(g,commit?-g.dir*g.travel:0);
      setTimeout(finish,250);
    }
    menu.addEventListener('touchstart',event=>{
      if(gesture?.layer){cleanup(gesture);gesture=null;blockTouchClick=true;return;}
      gesture=null;
      blockTouchClick=!!settling;
      if(settling||!enabled()||event.touches.length!==1||
          event.target.closest?.('#categories,#groups,#menu-search,input,textarea,select,[contenteditable=true]'))return;
      const t=event.touches[0];
      gesture={id:t.identifier,x:t.clientX,y:t.clientY,axis:null,cat:categoryKey,group:groupIndex};
    },{passive:true});
    menu.addEventListener('touchmove',event=>{
      const g=gesture;
      if(!g)return;
      if(!stable(g)||event.touches.length!==1||event.touches[0].identifier!==g.id){
        gesture=null;if(g.layer)cleanup(g);return;
      }
      const t=event.touches[0], dx=t.clientX-g.x, dy=t.clientY-g.y;
      if(!g.axis&&Math.max(Math.abs(dx),Math.abs(dy))>=12){
        if(Math.abs(dx)>Math.abs(dy)*1.35)g.axis='horizontal';
        else if(Math.abs(dy)>=Math.abs(dx))g.axis='vertical';
      }
      if(g.axis==='horizontal'){
        if(event.cancelable)event.preventDefault();
        drag(g,dx);
      }
    },{passive:false});
    menu.addEventListener('touchcancel',()=>{
      const g=gesture;gesture=null;if(g?.layer)settle(g,false);
    },{passive:true});
    menu.addEventListener('touchend',event=>{
      const g=gesture;gesture=null;
      if(g?.axis!=='horizontal'||!g.layer)return;
      const t=Array.from(event.changedTouches).find(x=>x.identifier===g.id);
      if(!t||!stable(g)||event.touches.length){settle(g,false);return;}
      const dx=t.clientX-g.x,dy=t.clientY-g.y,threshold=Math.max(46,Math.min(72,g.width*.14));
      blockTouchClick=true;
      if(event.cancelable)event.preventDefault();
      const commit=!!g.next&&g.dir===(dx<0?1:-1)&&Math.abs(dx)>=threshold&&Math.abs(dx)>=Math.abs(dy)*1.4;
      settle(g,commit);
    },{passive:false});
    menu.addEventListener('click',event=>{
      if(blockTouchClick&&(event.pointerType==='touch'||event.sourceCapabilities?.firesTouchEvents)){
        event.preventDefault();event.stopImmediatePropagation();blockTouchClick=false;
      }
    },true);
    window.addEventListener('resize',()=>{
      if(gesture?.layer)cleanup(gesture);
      if(settling)cleanup(settling);
      gesture=null;
    },{passive:true});
  }
  setupMenuSwipe();
  $('search').addEventListener('input',e=>{""", 1),
    (r"""$('dish-add').disabled=!option||!line&&currentDish.item.available===false;""", r"""$('dish-add').disabled=!option||(!line||currentDish.adding)&&currentDish.item.available===false||currentDish.adding&&!!line&&line.quantity>=99;""", 1),
    (r"""$('dish-add').textContent=line?'Готово':option?""", r"""$('dish-add').textContent=line&&!currentDish.adding?'Готово':option?""", 1),
    (r"""if(cart.has(selectedDishKey())) { closeDish(); return; }""", r"""if(!currentDish.adding&&cart.has(selectedDishKey())) { closeDish(); return; }""", 1),
    (r"""  function cartKey(itemId,optionId)""", r"""  function dishOption(item, encoded) {
    if(typeof encoded!=='string') return null;
    const [baseId,...ids]=encoded.split('~');
    const base=item.options.find(o=>o.id===baseId);
    if(!base||!ids.length) return base||null;
    const allowed=item.toppings||[];
    const picked=ids.map(id=>allowed.find(t=>t.id===id));
    if(picked.some(t=>!t)||ids.length>(item.topping_limit||0)||ids.join('~')!==[...new Set(ids)].sort().join('~')||!Number.isSafeInteger(base.amount))return null;
    const amount=base.amount+picked.reduce((sum,t)=>sum+t.amount,0);
    return {...base,id:encoded,amount,price:money(amount),label:[base.label,...picked.map(t=>t.label)].filter(Boolean).join(' · ')};
  }
  function dishSelectionId() {
    return currentDish?.optionId?[currentDish.optionId,...currentDish.toppingIds].join('~'):null;
  }
  function paintDishToppings() {
    const {item,editKey,toppingIds}=currentDish;
    const field=$('dish-toppings'), list=$('dish-topping-options');
    const selected=(item.toppings||[]).filter(t=>toppingIds.includes(t.id));
    const label=selected.map(t=>t.label).join(', ')||'Без топинга';
    $('dish-topping-summary').textContent=label;
    $('dish-topping-edit').hidden=!editKey||!selected.length;
    $('dish-topping-edit').textContent=selected.length?'Топинги: '+label:'';
    field.hidden=!item.toppings?.length||!!editKey;
    list.replaceChildren();
    if(field.hidden)return;
    const available=!!currentDish.item.options.find(o=>o.id===currentDish.optionId&&Number.isSafeInteger(o.amount));
    const make=(name,pressed,suffix,apply,disabled=false)=>{
      const b=button('', 'dish-topping-choice',apply);
      b.setAttribute('aria-pressed',String(pressed));b.disabled=disabled;
      b.append(node('span','',name),node('small','',suffix));
      return b;
    };
    const toggle=ids=>{
      currentDish.toppingIds=ids.sort();
      const index=[...list.children].indexOf(document.activeElement);
      paintDishToppings(); updateDishAction();
      if(index>=0)list.children[index]?.focus({preventScroll:true});
    };
    list.append(make('Без топинга',!selected.length,'',()=>toggle([])));
    for(const t of item.toppings){
      const on=toppingIds.includes(t.id), max=item.topping_limit||1;
      list.append(make(t.label,on,t.amount===0?'Бесплатно':'+'+money(t.amount),()=>{
        if(on)toggle(toppingIds.filter(id=>id!==t.id));
        else if(max===1)toggle([t.id]);
        else if(toppingIds.length<max)toggle([...toppingIds,t.id]);
      },!available||(!on&&max>1&&toppingIds.length>=max)));
    }
  }
  function paintExistingDishLines() {
    const {item,category,editKey}=currentDish;
    const field=$('dish-existing'), list=$('dish-existing-lines');
    field.hidden=!!editKey||!item.toppings?.length||itemCartLines(item.id).length<2;
    list.replaceChildren();
    if(field.hidden)return;
    for(const [key,line] of itemCartLines(item.id)){
      const opt=dishOption(item,line.optionId);
      if(!opt)continue;
      list.append(button((opt.label||'Без топинга')+' · '+line.quantity+' шт.', 'dish-topping-choice',()=>{
        closeDish();showDish(item,category,key);
      }));
    }
  }
  function cartKey(itemId,optionId)""", 1),
    (r"""option=product?.item.options.find(o=>o.id===line.optionId);""", r"""option=product?dishOption(product.item,line.optionId):null;""", 1),
    (r"""return currentDish?.optionId?cartKey(currentDish.item.id,currentDish.optionId):null;""", r"""return currentDish?.optionId?cartKey(currentDish.item.id,dishSelectionId()):null;""", 1),
    (r"""item.options.length===1&&quantity>=99""", r"""item.options.length===1&&!item.toppings?.length&&quantity>=99""", 1),
    (r"""(item.options.length===1?(quantity?'Увеличить: ':'Добавить: '):'Выбрать вариант: ')""", r"""(item.toppings?.length?'Выбрать топинг: ':item.options.length===1?(quantity?'Увеличить: ':'Добавить: '):'Выбрать вариант: ')""", 1),
    (r"""currentDish.item.options.find(o=>o.id===currentDish.optionId);""", r"""dishOption(currentDish.item,dishSelectionId());""", 3),
    (r"""const {item,optionId}=currentDish,option=item.options.find(o=>o.id===optionId);""", r"""const {item}=currentDish,option=dishOption(item,dishSelectionId());""", 1),
    (r"""$('dish-quantity').hidden=!option;""", r"""$('dish-quantity').hidden=!option||(!line&&!!currentDish.item.toppings?.length);""", 1),
    (r"""const quantity=cart.get(cartKey(currentDish.item.id,label.dataset.optionId))?.quantity||0;""", r"""const quantity=itemCartLines(currentDish.item.id).reduce((sum,[,l])=>sum+(l.optionId.split('~')[0]===label.dataset.optionId?l.quantity:0),0);""", 1),
    (r"""function showDish(item, category, editKey=null) {""", r"""function showDish(item, category, editKey=null, revealToppings=false, revealExisting=false) {""", 1),
    (r"""    currentDish={item,category,editKey,optionId:editing?.optionId??(item.options.length===1?item.options[0].id:selected.length===1?selected[0][1].optionId:null)};""", r"""    const [existingOption,...toppingIds]=(editing?.optionId||'').split('~');
    currentDish={item,category,editKey,toppingIds,adding:revealToppings,optionId:existingOption||(item.options.length===1?item.options[0].id:selected.length===1?selected[0][1].optionId.split('~')[0]:null)};
    $('dish-toppings').open=revealToppings;
    $('dish-existing').open=revealExisting;""", 1),
    (r"""$('dish-description').textContent = item.description || 'Подробный состав можно уточнить у официанта.';""", r"""$('dish-description').textContent = (item.toppings_source==='description'?'':item.description) || 'Подробный состав можно уточнить у официанта.';""", 1),
    (r"""$('dish-footer').textContent = category.footer || '';""", r"""$('dish-footer').textContent = item.toppings_source==='footer'?'':(category.footer||'');""", 1),
    (r"""currentDish.optionId=option.id;renderDishDetails();updateDishAction();""", r"""currentDish.optionId=option.id;renderDishDetails();paintDishToppings();updateDishAction();""", 1),
    (r"""    renderDishDetails();
    updateDishAction();""", r"""    renderDishDetails();
    paintDishToppings();
    paintExistingDishLines();
    updateDishAction();""", 1),
    (r"""const row=node('div','item-row');row.dataset.itemId=item.id;""", r"""const row=node('div','item-row');row.dataset.itemId=item.id;
      row.addEventListener('click',e=>{if(!e.defaultPrevented&&!e.target.closest?.('button,a,input,label'))showDish(item,cat);});""", 1),
    (r"""if(item.options.length===1&&Number.isSafeInteger(item.options[0].amount))addProduct(item,item.options[0]);else showDish(item,cat);""", r"""if(item.toppings?.length)showDish(item,cat,null,true);else if(item.options.length===1&&Number.isSafeInteger(item.options[0].amount))addProduct(item,item.options[0]);else showDish(item,cat);""", 1),
    (r"""else if(lines.length)showDish(item,cat);""", r"""else if(lines.length)showDish(item,cat,null,false,true);""", 1),
    (r"""        if(item.options.length!==1){showDish(item,cat);return;}
        editProductQuantity(item,item.options[0]);""", r"""        const lines=itemCartLines(item.id);
        if(lines.length===1){const opt=dishOption(item,lines[0][1].optionId);if(opt)editProductQuantity(item,opt);return;}
        if(item.options.length!==1||item.toppings?.length){showDish(item,cat,null,false,true);return;}
        editProductQuantity(item,item.options[0]);""", 1),
)

def topping_preview_assets(html, js):
    facts = '    <div id="dish-facts" class="dish-facts" hidden>'
    footer = '    <p id="dish-footer" class="dish-footer"></p>'
    if html.count(facts) != 1 or html.count(footer) != 1 or any(js.count(before) != count for before, _, count in REPLACEMENTS):
        logging.warning("Dish topping preview anchors changed; leaving the base dish UI intact")
        return html, js
    for before, after, _ in REPLACEMENTS:
        js = js.replace(before, after)
    return html.replace(facts, TOPPING_HTML + facts, 1).replace(footer, EXISTING_HTML + footer, 1), js
