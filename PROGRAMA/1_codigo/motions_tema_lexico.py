# CineCaptions · By Cinema Productions
# 1_codigo/motions_tema_lexico.py — v6.14 «Motions del tema»: la biblioteca (los objetos de remotion/src/tema) y las palabras que los llaman en seis idiomas.
"""
Cada objeto, en una ficha de texto:

    nombre | temas a los que pertenece | qué se ve (lo lee la IA) | segundos en pantalla tras el golpe | golpes de más (s tras el primero; el sonido) | banderas
      es: palabras y raíces (con «*», todo lo que empiece así; con «_», varias palabras seguidas)
      en: …  pt: …  fr: …  it: …  de: …

banderas: contable = «tres recámaras» → tres · nivel = se entiende a medio hacer (antes → después) · num = pinta la cifra dentro de su dibujo · viaja = puede ir de A a B
          · ancho = se dibuja 1,5 veces más ancho que alto · anti = se entiende negado («sin deudas» → la cadena se rompe) · crece = pequeño → grande
"""
FICHAS = '''
casa | inmobiliaria construccion familia | una casa que se construye planta a planta y recibe su llave | 2.3 | .72 | contable nivel crece
 es: casa casas hogar vivienda* residencia residencial chalet* propiedad propiedades inmueble* inmobiliaria* bienes_raices
 en: house houses home homes property properties realtor* real_estate
 pt: casa casas lar moradia* imovel imoveis imobiliaria*
 fr: maison maisons logement* immobilier*
 it: casa case abitazion* immobiliar* villa
 de: haus hauser zuhause immobilie*
puerta | inmobiliaria | una llave que gira y abre la puerta de una casa iluminada | 2.2 | .18 .5 | nivel
 es: llave llaves estrena* mudarte mudarse mudanza* puerta puertas
 en: key keys move_in moving_in door doors
 pt: chave chaves mudanca porta portas
 fr: cle cles cl* demenag* porte
 it: chiave chiavi trasloc* porta
 de: schlussel umzug tur turen
plano | inmobiliaria construccion | el plano de una casa que se levanta en 3D con sus cuartos y sus metros | 2.4 | .34 | num nivel
 es: metros_cuadrados m2 plano planos distribucion superficie terreno lote ampli*
 en: square_feet square_meters sqft floor_plan blueprint* layout
 pt: metros_quadrados planta_baixa terreno
 fr: metres_carres plan_de terrain
 it: metri_quadrati planimetri* terreno
 de: quadratmeter grundriss* grundstuck*
edificio | inmobiliaria negocios construccion | torres que crecen y encienden sus ventanas | 2.2 | .3 | nivel crece
 es: edificio* torre torres departamento* apartamento* condominio* oficina* rascacielo* ciudad
 en: building buildings tower towers apartment* condo* office offices skyscraper* city
 pt: predio predios torre apartamento* escritorio cidade
 fr: immeuble* tour appartement* bureau bureaux ville
 it: palazz* torre appartament* ufficio uffici citta
 de: gebaude hochhaus* wohnung wohnungen buro stadt
cartel | inmobiliaria | el cartel de «se vende» que cae, se balancea y recibe el sello | 2.4 | .62 | texto
 es: se_vende en_venta vendida vendido vendimos se_renta en_renta alquiler* renta rentar alquilar
 en: for_sale sold for_rent rent rental* listing*
 pt: a_venda vende_se vendido aluguel alugar
 fr: a_vendre vendu a_louer location
 it: in_vendita vendut* affitt*
 de: zu_verkaufen verkauft vermieten miete
ubicacion | inmobiliaria viajes comida | un mapa en 3D con su barrio donde cae el pin | 2.4 | .2 | lugar
 es: ubicacion ubicad* zona colonia barrio vecindario direccion encuentranos visitanos llega cerca_de
 en: location located neighborhood address find_us visit_us near_the
 pt: localizacao localizad* bairro endereco visite
 fr: emplacement quartier adresse situe* venez_nous
 it: posizione quartiere indirizzo vieni_a_trovarci zona
 de: lage standort viertel adresse besuchen
habitacion | inmobiliaria | un cuarto donde cae la cama, sus almohadas y se enciende la lámpara | 2.1 | .2 .32 | contable
 es: recamara* habitacion habitaciones dormitorio* cuarto cuartos cama camas dormir
 en: bedroom* bed beds room rooms sleep
 pt: quarto quartos dormitorio* cama dormir
 fr: chambre chambres lit dormir
 it: camera_da_letto camere stanza stanze letto dormire
 de: schlafzimmer zimmer bett schlafen
banera | inmobiliaria belleza | una bañera que se llena de agua y espuma | 2.1 | .3 | contable
 es: bano banos banera tina jacuzzi ducha regadera spa
 en: bathroom* bathtub bath baths shower
 pt: banheiro* banheira chuveiro
 fr: salle_de_bain* baignoire douche
 it: bagno bagni vasca doccia
 de: badezimmer badewanne dusche
firma | legal inmobiliaria negocios | un contrato que se firma con pluma y recibe su sello | 2.4 | .1 .86 | texto
 es: contrato* firma firmar firmamos firmas escritura escrituras acuerdo clausula* documento documentos testamento notari* papeleo tramite*
 en: contract* sign signed signature agreement paperwork notary lease document documents
 pt: contrato* assinar assinatura acordo documento* cartorio escritura
 fr: contrat* signer signature accord document* notaire
 it: contratt* firmare firma accordo document* notaio
 de: vertrag vertrage unterschreib* unterschrift vereinbarung dokument* notar
plato | comida | un plato que se destapa y suelta vapor | 2.2 | .1 | nivel
 es: plato platos platillo* restaurante* chef menu gourmet delicios* especialidad* cena almuerzo comida comidas comer gastronomi* sabor sabores
 en: dish dishes restaurant* chef menu gourmet delicious meal meals dinner lunch food tasty flavor* flavour*
 pt: prato pratos restaurante* chef cardapio delicios* jantar almoco comida sabor* saboros*
 fr: plat plats restaurant* chef menu delicieu* repas diner dejeuner nourriture saveur*
 it: piatto piatti ristorant* chef menu delizios* cena pranzo cibo sapor*
 de: gericht gerichte restaurant* koch speisekarte kostlich* essen abendessen mittagessen geschmack
sarten | comida | verduras que saltan en una sartén al fuego | 2.2 | .5 | -
 es: sarten sofrie* sofreir frie* freir saltea* cocina cocinar cocinamos cocinas ingrediente* verdura* receta_facil
 en: pan skillet fry fried stir_fry cook cooking cooked kitchen ingredient* vegetable* sizzl*
 pt: frigideira frita* fritar refoga* cozinha cozinhar ingrediente* legume*
 fr: poele frire cuisine cuisiner cuit* ingredient* legume*
 it: padella friggere cucina cucinare ingredient* verdur*
 de: pfanne braten kochen kuche zutat* gemuse
hamburguesa | comida | una hamburguesa que se arma capa a capa | 2.1 | .2 .42 | contable
 es: hamburguesa* burger burgers sandwich torta tortas lonche
 en: burger* hamburger* cheeseburger* sandwich*
 pt: hamburguer* lanche lanches sanduiche*
 fr: burger* hamburger* sandwich*
 it: hamburger* panino panini
 de: burger* hamburger* sandwich*
pizza | comida | una pizza de la que sale una rebanada con queso que se estira | 2.2 | .16 | contable
 es: pizza* rebanada* queso mozzarella
 en: pizza* slice cheese
 pt: pizza* fatia queijo
 fr: pizza* fromage
 it: pizza* pizze fetta formaggio
 de: pizza* kase
brindis | comida bodas negocios | dos copas que chocan y salpican | 2.1 | .1 | -
 es: brindis brindar brindemos brindamos salud_por copa copas vino vinos champan champana coctel* bebida bebidas celebra celebrar celebremos celebramos celebracion
 en: toast cheers wine wines champagne cocktail* drink drinks celebrate celebrating celebration
 pt: brinde brindar vinho* taca champanhe coquetel* bebida* celebrar comemorar
 fr: trinquer sante vin vins champagne cocktail* boisson* celebrer feter
 it: brindisi brindare vino vini calice cocktail bevand* festeggiare
 de: anstossen prost wein weine sekt cocktail* getrank* feiern
receta | comida | la hoja de una receta con sus ingredientes que se van marcando | 2.6 | .18 .38 .58 | texto lista
 es: receta recetas ingredientes_son paso_a_paso
 en: recipe recipes
 pt: receita receitas
 fr: recette recettes
 it: ricetta ricette
 de: rezept rezepte
cuchillo | comida | un cuchillo que rebana una zanahoria | 2.0 | .2 .4 .6 .8 | -
 es: pica picar picamos rebana* trocea* cebolla* ajo zanahoria* cuchillo pepino
 en: chop chopped dice slice_the knife onion* garlic carrot*
 pt: pique picar fatie cebola* alho cenoura* faca
 fr: couper_les hacher emince* oignon* ail carotte* couteau
 it: tagliare_le tritare affett* cipoll* aglio carot* coltello
 de: schneiden hacken zwiebel* knoblauch karotte* messer
cafe | comida negocios | una taza que se llena de café | 2.2 | .3 | contable
 es: cafe cafes cafecito capuchino espresso cafeteria desayuno desayunar taza tazas
 en: coffee espresso cappuccino latte breakfast cup cafe
 pt: cafe cafezinho cappuccino xicara
 fr: cafe cafes cappuccino petit_dejeuner tasse
 it: caffe cappuccino colazione tazza
 de: kaffee cappuccino fruhstuck tasse
olla | comida | una olla al fuego que hierve y hace bailar su tapa | 2.2 | .3 | -
 es: olla hierve hervir hirviendo sopa* caldo guiso guisado salsa salsas estofado frijoles arroz
 en: pot boil* soup* stew* sauce* broth simmer rice
 pt: panela ferv* sopa* molho* caldo ensopado arroz feijao
 fr: casserole bouill* soupe* sauce* mijot* riz
 it: pentola boll* zuppa* sugo salsa* brodo riso
 de: topf koch_auf suppe* sosse sauce eintopf reis
mesa | comida | una mesa para dos que se pone, con su vela y su reserva | 2.3 | .25 .42 | texto
 es: reserva reservar reserven reservacion* mesa mesas cita_romantica velada
 en: reservation* book_a_table reserve table tables date_night
 pt: reserva* reservar mesa mesas
 fr: reservation* reserver table tables
 it: prenot* tavolo tavoli
 de: reservier* tisch tische
tienda | negocios | una tienda que baja su toldo, enciende el escaparate y abre | 2.4 | .16 .5 | texto
 es: tienda tiendas negocio negocios local empresa empresas emprende* emprendimiento emprendedor* comercio abrimos sucursal* franquicia*
 en: shop shops store stores business businesses startup* entrepreneur* small_business franchise*
 pt: loja lojas negocio negocios empresa empresas empreend* comercio franquia*
 fr: boutique* magasin* entreprise* entrepreneur* commerce franchise*
 it: negozio negozi azienda aziende impresa imprenditor* attivita franchis*
 de: laden geschaft geschafte unternehmen* firma firmen selbststandig*
grafico | negocios finanzas marketing | barras y una flecha que cae y remonta hasta arriba | 2.6 | .4 .83 | num nivel
 es: ventas venta crecer crecio crece crecimiento crecen aumento aumentar aumenta aumentaron resultado* ingresos ganancia* facturacion facturar triplic* duplic* multiplic* rentab* exito subio subieron
 en: sales growth grow grew growing increase* revenue profit* results double* triple* success earnings
 pt: vendas venda crescer cresceu crescimento aumento aumentar resultado* receita_bruta lucro* faturamento dobr* triplic* sucesso
 fr: ventes vente croissance croitre augment* resultat* revenu* benefice* doubl* tripl* succes
 it: vendite vendita crescita crescere aumento aumentare risultat* ricavi guadagn* fatturato raddopp* triplic* successo
 de: verkaufe umsatz wachstum wachsen steiger* ergebnis* gewinn* verdoppel* verdreifach* erfolg
diana | negocios marketing fitness | una flecha que da en el centro de la diana | 2.0 | - | -
 es: meta metas objetivo* enfoc* enfoque estrateg* precis* publico_objetivo cliente_ideal nicho
 en: goal goals target targets focus* strateg* precis* niche audience
 pt: meta metas objetivo* foco focar estrateg* nicho
 fr: objectif* but cible cibler strateg* niche
 it: obiettiv* traguard* strateg* nicchia
 de: ziel ziele zielgruppe strateg* fokus*
cohete | negocios marketing tecnologia | un cohete que despega con su humo | 2.1 | .1 | -
 es: despeg* lanz* cohete impuls* arranc* rapidisimo
 en: launch* rocket skyrocket* boost* take_off takeoff
 pt: decol* lanc* foguete impulsion* alavanc*
 fr: decoll* lanc* fusee propuls* boost*
 it: decoll* lanci* lancia* razzo spinta
 de: starte* abheb* rakete durchstart*
paquete | negocios marketing | una caja que cae, se abre y saca el producto | 2.3 | .26 .5 | contable viaja
 es: producto productos paquete* envio envios enviamos pedido* entrega* caja cajas catalogo a_domicilio
 en: product products package* shipping ship delivery order orders box boxes parcel*
 pt: produto produtos pacote* envio entrega* pedido* encomenda* caixa
 fr: produit produits colis livraison* livrer commande* carton
 it: prodotto prodotti pacco pacchi spedizion* consegn* ordine ordini scatola
 de: produkt* paket* lieferung* versand bestellung* kiste
trato | negocios legal | dos manos que se estrechan | 2.0 | .15 | -
 es: trato negociar negociacion alianza* socio socios confianza acuerdo_con cerrar_la_venta cierre_de aliado*
 en: deal deals partner* partnership* negotiat* trust handshake close_the_sale
 pt: negociar negociacao parceir* parceria* confianca socio*
 fr: negoci* partenaire* partenariat* confiance associe*
 it: trattativ* negoziare partner* fiducia soci socio
 de: verhandel* partner* vertrauen handschlag
equipo | negocios educacion | tres personas que forman equipo alrededor de un engranaje | 2.2 | .12 .36 | -
 es: equipo equipos colaborador* empleado* trabajamos_juntos talento liderazgo lider lideres personal trabajadores organizacion*
 en: team teams teamwork employee* staff leader* leadership coworker* organization*
 pt: equipe equipes time_de funcionari* lider* lideranca colaborador*
 fr: equipe equipes employe* leader* collegue* collaborateur*
 it: squadra team dipendent* leader* colleg* collaborator*
 de: team teams mitarbeiter* fuhrung* kollegen
embudo | marketing negocios | un embudo donde entran personas y salen monedas | 2.6 | .45 .7 | -
 es: embudo* prospecto* leads lead conversion* convertir captar_clientes clientes_nuevos conseguir_clientes mas_clientes
 en: funnel* leads lead prospect* conversion* convert get_clients more_customers more_clients
 pt: funil leads conversao converter captar_clientes mais_clientes
 fr: entonnoir* tunnel_de_vente prospect* conversion* plus_de_clients
 it: imbuto funnel conversion* contatti piu_clienti
 de: trichter funnel leads konversion mehr_kunden
monedas | finanzas negocios | pilas de monedas que crecen y una flecha hacia arriba | 2.4 | .3 .62 | nivel crece
 es: inversion* invertir inviert* invertido interes_compuesto rendimiento* patrimonio riqueza rico ricos fortuna capital economi* millonari*
 en: invest* investment* compound_interest wealth* rich returns capital econom* millionaire*
 pt: invest* juros_compostos rendimento* patrimonio riqueza rico capital econom* milionari*
 fr: invest* interets_composes rendement* patrimoine riche* richesse capital econom* millionnaire*
 it: invest* interesse_composto rendiment* patrimonio ricchezza ricco capitale econom* milionari*
 de: invest* zinseszins rendite* vermogen reich reichtum kapital wirtschaft* millionar*
hucha | finanzas familia | una alcancía de cerdito que recibe monedas | 2.1 | .5 | -
 es: ahorr* alcancia guardar_dinero fondo_de_emergencia
 en: save_money saving savings piggy_bank emergency_fund
 pt: poupar poupanca economizar guardar_dinheiro cofrinho reserva_de_emergencia
 fr: epargn* economiser tirelire mettre_de_cote
 it: risparmi* salvadanaio
 de: spar* sparschwein rucklagen
billetes | finanzas negocios | un abanico de billetes que se abre y vuela | 2.2 | .2 | -
 es: dinero efectivo billete* plata lana dolares euros pesos sueldo* salario* quincena pago pagan pagar cobra cobrar cobro ganar_dinero
 en: money cash bucks dollars salary salaries paycheck* income paid
 pt: dinheiro grana dolares reais euros salario* renda pagar pago ganhar_dinheiro
 fr: argent espece* euros dollars salaire* paie payer revenu_mensuel
 it: soldi denaro contanti euro dollari stipendi* pagare pagato
 de: geld bargeld euro dollar gehalt* lohn bezahl*
tarjeta | finanzas marketing | una tarjeta que paga en la terminal y sale el visto | 2.2 | .34 | num
 es: tarjeta tarjetas compra compras comprar compraste pago_con precio precios cuesta cuestan costo vale_solo mensualidad* a_meses
 en: card cards credit_card purchase* buy bought price prices pricing costs cost checkout subscription*
 pt: cartao cartoes compra* comprar preco precos custa custo parcela* mensalidade*
 fr: carte_bancaire carte cartes achat* acheter prix coute abonnement*
 it: carta_di_credito acquist* comprare prezzo prezzi costa abbonament*
 de: karte kreditkarte kauf* preis preise kostet abo
caja_fuerte | finanzas legal | una caja fuerte que gira su rueda y se abre llena de oro | 2.4 | .1 .66 | -
 es: caja_fuerte proteger_tu_dinero patrimonio_familiar oro tesoro* secreto secretos boveda banco bancos
 en: safe_deposit vault gold treasure* secret secrets bank banks
 pt: cofre ouro tesouro* segredo segredos banco bancos
 fr: coffre or tresor* secret secrets banque banques
 it: cassaforte oro tesor* segreto segreti banca banche
 de: tresor gold schatz* geheimnis* bank banken
recibo | finanzas legal | un recibo que se imprime con su total | 2.2 | .38 | num
 es: impuesto impuestos factura facturas recibo* gasto gastos gastar gastas cuenta_de sat iva declaracion presupuesto* cotiza*
 en: tax taxes invoice* receipt* expense* spend spending bill bills budget* quote
 pt: imposto impostos nota_fiscal recibo* gasto gastos gastar despesa* orcamento*
 fr: impot impots facture* recu depense* depenser budget* devis tva
 it: tasse tassa fattur* ricevut* spes* spendere budget preventiv* iva
 de: steuer* rechnung* quittung* ausgabe* ausgeben budget* angebot
planta | finanzas negocios | una maceta donde crece una planta que da monedas | 2.4 | .2 .5 | nivel crece
 es: ingreso_pasivo ingresos_pasivos hacer_crecer_tu semilla_de frutos_de cosecha*
 en: passive_income grow_your nest_egg
 pt: renda_passiva fazer_crescer
 fr: revenu_passif revenus_passifs faire_grandir
 it: reddito_passivo far_crescere
 de: passives_einkommen
deuda | finanzas legal | la bola y la cadena de una deuda que se rompe | 2.2 | - | anti nivel
 es: deuda deudas endeudad* debes_dinero prestamo* hipoteca* credito creditos interes intereses
 en: debt debts loan loans mortgage* interest credit
 pt: divida dividas endividad* emprestimo* hipoteca financiamento juros credito
 fr: dette dettes endett* pret credit* hypotheque*
 it: debito debiti indebitat* prestit* mutuo mutui interess* credito
 de: schulden schuld kredit kredite darlehen hypothek* zinsen
billetera | finanzas | una cartera de la que se van volando los billetes | 2.3 | .3 .75 | -
 es: cartera billetera bolsillo se_te_va fuga perder_dinero pierdes_dinero caro cara_la carisimo
 en: wallet pocket broke losing_money lose_money expensive
 pt: carteira bolso perder_dinheiro caro cara
 fr: portefeuille poche perdre_de_l_argent cher chere
 it: portafoglio tasca perdere_soldi caro
 de: brieftasche geldbeutel geld_verlieren teuer
brote | ambiente | una mano que sostiene tierra de la que brota una planta | 2.3 | .2 | nivel crece
 es: semilla* sembrar siembra brot* cultiv* germin* reforest* huerto* plantar sustentab* sostenib* ecolog*
 en: seed seeds sprout* plant_a planting grow_food vegetable_garden reforest* sustainab* ecolog* eco_friendly
 pt: semente* plantar brot* cultiv* reflorest* horta* sustentav* sustentab* ecolog*
 fr: graine* planter pousse* cultiv* reforest* potager durable* ecolog*
 it: seme semi piantare germogli* coltiv* rifores* sostenib* ecolog*
 de: samen pflanzen keim* anbau* aufforst* nachhaltig* okolog*
eco | ambiente educacion tecnologia | una planta que brota de un engranaje, con su bosque: la ingeniería al servicio de la naturaleza | 2.5 | .1 .45 | nivel
 es: ingenieria_ambiental tecnologia_verde ingeniera_ambiental ingeniero_ambiental ciencias_ambientales ingenieria_forestal
 en: environmental_engineer* green_tech clean_tech environmental_science*
 pt: engenharia_ambiental tecnologia_verde
 fr: genie_environnemental ingenierie_environnementale technologie_verte
 it: ingegneria_ambientale tecnologia_verde
 de: umwelttechnik umweltingenieur*
planeta | ambiente viajes | el planeta que gira y del que nacen árboles y molinos | 2.6 | .2 .5 | nivel
 es: ambiental* medio_ambiente medioambiente* planeta tierra_madre clima climatic* calentamiento naturaleza mundo mundial global ecosistema* biodiversidad
 en: environment* planet earth climate global_warming nature world global ecosystem* biodiversity
 pt: ambiental* meio_ambiente planeta clima climatic* aquecimento natureza mundo global ecossistema* biodiversidade
 fr: environnement* planete climat* rechauffement nature monde mondial* ecosysteme* biodiversite
 it: ambiental* ambiente pianeta clima climatic* riscaldamento natura mondo globale ecosistem* biodiversita
 de: umwelt* planet erde klima* erwarmung natur welt global* okosystem* artenvielfalt
gota | ambiente salud | una gota que cae y llena de vida una pecera | 2.3 | .1 | -
 es: agua aguas rio rios lluvia lluvias gota gotas sequia hidrat* lago laguna humedal*
 en: water river rivers rain drop drops drought hydrat* lake wetland*
 pt: agua aguas rio rios chuva* gota* seca hidrat* lago
 fr: eau eaux riviere* pluie* goutte* secheresse hydrat* lac
 it: acqua acque fiume fiumi pioggia goccia gocce siccita idrat* lago
 de: wasser fluss flusse regen tropfen durre hydrat* see
fabrica | ambiente | una fábrica cuyo humo negro se limpia y se llena de verde | 2.6 | .35 .8 | nivel
 es: contamin* fabrica* industria* humo emision* carbono smog polucion mineria petrole*
 en: pollut* factory factories industr* smoke emission* carbon smog mining oil_company
 pt: polui* contamin* fabrica* industri* fumaca emiss* carbono mineracao petrole*
 fr: pollu* usine* industri* fumee* emission* carbone petrol*
 it: inquin* fabbric* industri* fumo emission* carbonio petrol*
 de: verschmutz* fabrik* industrie* rauch emission* kohlenstoff bergbau
turbina | ambiente tecnologia | molinos de viento que giran y placas solares | 2.3 | .16 .3 | -
 es: energia_solar energia_limpia energias_renovables renovable* paneles_solares panel_solar solar eolic* electricidad energia energetic*
 en: solar wind_power renewable* clean_energy electricity energy
 pt: energia_solar renovav* painel_solar eolic* eletricidade energia
 fr: solaire* renouvelable* eolien* electricite energie*
 it: solare solari rinnovabil* eolic* elettricita energia
 de: solar* erneuerbar* windkraft strom energie*
reciclar | ambiente | un bote verde que recibe botellas y papel y los recicla | 2.3 | .18 .38 .7 | -
 es: recicl* basura residuo* desecho* plastico plasticos reutiliz* reduc* desperdici*
 en: recycl* trash garbage waste plastic plastics reus* reduce
 pt: recicl* lixo residuo* plastico* reutiliz* reduz* desperdici*
 fr: recycl* dechet* poubelle plastique* reutilis* reduir* gaspill*
 it: ricicl* rifiut* spazzatura plastica riutilizz* ridurre spreco
 de: recycel* recycling mull abfall* plastik wiederverwend*
arbol | ambiente familia | un árbol que crece desde el tronco y da frutos | 2.4 | .1 .36 | nivel crece contable
 es: arbol arboles bosque* selva* forestal deforest* raices tala
 en: tree trees forest* jungle deforest* roots woods
 pt: arvore arvores floresta* mata desmat* raizes
 fr: arbre arbres foret* jungle deforest* racines
 it: albero alberi bosco boschi foresta* deforest* radici
 de: baum baume wald walder dschungel abholz* wurzeln
oceano | ambiente viajes | un pez en un mar que se limpia de plásticos | 2.4 | .55 | nivel
 es: oceano* mar mares marino marina peces pez arrecife* coral corales pesca
 en: ocean* sea seas marine fish reef* coral
 pt: oceano* mar mares marinh* peixe* recife* coral
 fr: ocean* mer mers marin* poisson* recif* corail
 it: oceano oceani mare mari marin* pesce pesci barriera corall*
 de: ozean* meer meere fisch* riff* koralle*
libro | educacion | un libro que se abre y del que salen ideas, letras y mundos | 2.4 | .15 .4 | -
 es: conocimiento* aprend* libro libros leer lectura* estudio estudiar estudia estudias estudios cultura historia_de saber sabiduria
 en: knowledge learn* book books read reading study studying studies culture wisdom
 pt: conhecimento* aprend* livro livros ler leitura estud* cultura sabedoria
 fr: connaissance* apprend* livre livres lire lecture etud* culture savoir
 it: conoscenz* impar* apprend* libro libri leggere lettura studi* cultura sapere
 de: wissen lernen gelernt buch bucher lesen studier* kultur
bombilla | educacion negocios marketing | una bombilla que parpadea y se enciende | 2.0 | .14 | -
 es: idea ideas creativ* innov* ocurr* inspir* solucion* truco trucos imagina* tip tips consejo consejos
 en: idea ideas creativ* innovat* inspir* solution* trick tricks imagine tip tips advice
 pt: ideia ideias criativ* inov* inspir* solucao solucoes truque* imagin* dica dicas conselho*
 fr: idee idees creativ* innov* inspir* solution* astuce* imagin* conseil*
 it: idea idee creativ* innov* ispir* soluzion* trucc* immagin* consigli*
 de: idee ideen kreativ* innov* inspir* losung* trick* stell_dir_vor tipp tipps
birrete | educacion | un birrete que se lanza al aire entre papelitos | 2.2 | .85 | -
 es: gradu* carrera carreras titulo titulado universidad* universitari* licenciatura diploma* maestria ingenieri* egresad* certific*
 en: graduat* degree degrees university universities college diploma* engineering certificat* major_in
 pt: formatura formad* graduac* carreira faculdade universidade* diploma* mestrado engenharia certific*
 fr: diplom* licence universite* carriere ingenieri* master certific*
 it: laurea* laureat* universita diploma* ingegneria carriera certific*
 de: abschluss* studium universitat* diplom* ingenieur* zertifi* karriere
pizarra | educacion | una pizarra donde se escribe una fórmula y una curva | 2.4 | .17 .34 .6 | texto
 es: clase clases taller talleres curso cursos profesor* maestr* escuela* ensen* leccion* formula matematica* explic* capacit* seminario*
 en: class classes workshop* course courses teacher* school* teach* lesson* formula math* explain* training seminar*
 pt: aula aulas oficina* curso cursos professor* escola* ensin* licao formula matematica* explic* treinamento
 fr: classe* cours atelier* formation* professeur* ecole* enseign* lecon* formule math* expliqu*
 it: lezion* corso corsi laboratorio professor* scuol* insegn* formula matematic* spieg*
 de: unterricht kurs kurse workshop* lehrer* schule* lehr* lektion* formel* mathe* erklar*
examen | educacion salud | una hoja que se va marcando y recibe un diez | 2.3 | .12 .42 | num lista
 es: examen examenes prueba pruebas calificacion* aprobar aprobe aprobado evaluacion* tarea tareas checklist requisito* lista_de
 en: exam exams test tests grade grades passed quiz* homework checklist requirement*
 pt: prova provas exame* nota_dez aprovad* avaliac* tarefa* requisito* checklist
 fr: examen* test epreuve* note reussi* evaluation* devoirs exigence* checklist
 it: esame esami test verifica voto promoss* valutazion* compit* requisit*
 de: prufung* test tests note bestanden aufgabe* checkliste anforderung*
lupa | educacion legal marketing | una lupa que recorre un documento y agranda lo importante | 2.2 | .2 | -
 es: investig* busca buscar busqueda* analiz* analisis descubr* revis* encontrar detalle* letra_pequena dato datos fuentes evidencia*
 en: research* search* analy* discover* review* find_out detail* fine_print data evidence sources
 pt: pesquis* busca buscar analis* descobr* revis* encontrar detalhe* dado dados evidencia*
 fr: recherch* cherch* analys* decouvr* verifi* detail* petits_caracteres donnee* preuve*
 it: ricerc* cerca cercare analis* scopr* controll* dettagli* dato dati prova_che
 de: forsch* such* analys* entdeck* pruf* detail* kleingedruckt* daten beweis*
saber | educacion tecnologia | el globo del mundo sobre un libro abierto, rodeado de letras de muchas lenguas | 2.6 | .3 | -
 es: wikipedia enciclopedia* idioma idiomas lengua lenguas internet biblioteca* saberes traduc* acceso_libre
 en: wikipedia encyclopedia* language languages internet library libraries translat* open_access
 pt: wikipedia enciclopedia* idioma* lingua* internet biblioteca* traduc* traduz*
 fr: wikipedia encyclopedie* langue* internet bibliotheque* tradu*
 it: wikipedia enciclopedi* lingua lingue internet bibliotec* tradu*
 de: wikipedia enzyklopadie* sprache* internet bibliothek* ubersetz*
puente | educacion construccion negocios | un puente que se construye tramo a tramo entre dos orillas y por el que cruza la información | 2.9 | .1 | nivel ancho
 es: puente puentes conect* unir unimos conexion* vincul* acercar brecha
 en: bridge bridges connect* unite link_between gap
 pt: ponte pontes conect* unir conexao conexoes vincul* aproximar
 fr: pont ponts connect* unir relier lien*
 it: ponte ponti colleg* conness* unire legame
 de: brucke brucken verbind* vernetz*
red | educacion marketing tecnologia | un libro que se vuelve una red de personas conectadas | 2.5 | .2 .4 | -
 es: comunidad* compart* difund* expand* red redes social sociales informacion divulg* colabor* participa* voluntari* gente personas
 en: communit* share sharing spread* expand* network* social information collaborat* participat* volunteer* people
 pt: comunidade* compartilh* difund* expand* rede redes social sociais informacao divulg* colabor* particip* voluntari* pessoas
 fr: communaute* partag* diffus* etend* reseau* social* information* collabor* particip* benevole* gens
 it: comunita condivid* diffond* espand* rete reti social* informazion* collabor* partecip* volontar* persone
 de: gemeinschaft* teilen verbreit* erweiter* netzwerk* sozial* information* mitmach* freiwillig* menschen
gafete | educacion negocios | el gafete de quien habla, con su nombre y a qué se dedica | 2.4 | .16 | persona
 es: me_llamo
 en: my_name_is
 pt: me_chamo
 fr: je_m_appelle
 it: mi_chiamo
 de: ich_heisse
balanza | legal ambiente | la balanza de la justicia que se inclina y encuentra su equilibrio | 2.4 | .5 | nivel
 es: justicia injusticia* juicio* derecho derechos ley leyes legal* juez jueces equidad igualdad equilibrio balance abogad* demanda* tribunal*
 en: justice injustice* trial* right rights law laws legal* judge* equity equality balance lawyer* attorney* lawsuit* court courts
 pt: justica injustica* julgamento* direito direitos lei leis legal* juiz* equidade igualdade equilibrio advogad* tribunal*
 fr: justice injustice* proces droit droits loi lois legal* juge* equite egalite equilibre avocat* tribunal*
 it: giustizia ingiustizi* process* diritto diritti legge leggi legal* giudic* equita uguaglianza equilibrio avvocat* tribunal*
 de: gerechtigkeit* gericht recht rechte gesetz* legal* richter* gleichheit gleichgewicht anwalt* klage*
movil | marketing tecnologia | un móvil que se llena de avisos y corazones | 2.5 | .17 .34 .51 | nivel
 es: celular* telefono* movil notificacion* mensaje mensajes whatsapp instagram tiktok facebook app aplicacion* pantalla pantallas
 en: phone* smartphone* cellphone* notification* message messages whatsapp instagram tiktok facebook app apps screen
 pt: celular* telefone* notificac* mensagem mensagens whatsapp instagram tiktok facebook app aplicativo* tela
 fr: telephone* smartphone* portable notification* message messages whatsapp instagram tiktok facebook appli application* ecran
 it: telefono telefoni cellulare smartphone notific* messaggi* whatsapp instagram tiktok facebook app schermo
 de: handy handys smartphone* telefon benachrichtigung* nachricht* whatsapp instagram tiktok facebook app apps bildschirm
megafono | marketing negocios | un megáfono que lanza sus ondas | 2.0 | .12 .24 | -
 es: anunci* publicidad promocion* promocionar difusion marca marcas campana_de campanas marketing mercadotecnia da_a_conocer
 en: announce* advertis* promot* brand brands branding campaign* marketing ads
 pt: anunci* publicidade promoc* divulgar marca marcas campanha* marketing
 fr: annonc* publicite promotion* promouvoir marque marques campagne* marketing
 it: annunc* pubblicita promozion* promuovere marchio campagn* marketing
 de: ankundig* werbung werbe* marke marken kampagne* marketing
iman | marketing negocios | un imán que atrae personas y corazones | 2.4 | .46 .66 | -
 es: atraer atrae atraes atraccion iman captar capta fidel* enamora* seduc*
 en: attract* magnet* captivate* loyal* engage engaging
 pt: atrair atrai ima captar fidel*
 fr: attir* aimant fidel* captiver
 it: attir* attrar* calamita fidel*
 de: anzieh* anzuziehen magnet* begeister* treue
post | marketing | una publicación que recibe un corazón y suma me gusta | 2.4 | .1 | num
 es: publicacion* publicar publica publicas post posts likes me_gusta contenido contenidos feed influencer* seguidor*
 en: post posts posting likes content feed influencer* follower*
 pt: publicac* publicar post posts curtida* conteudo* influencer* seguidor*
 fr: publication* publier post posts likes contenu* influenceur* abonnes
 it: pubblic* post like contenut* influencer* follower*
 de: beitrag* posten post posts likes inhalt* influencer* follower*
video | marketing | un reproductor que arranca y avanza | 2.2 | - | num
 es: video videos reel reels vistas viral virales reproducc* youtube canal editar edicion grabar graba transmision en_vivo
 en: video videos reel reels views viral youtube channel editing edit record recording livestream
 pt: video videos reel reels visualizac* viral virais youtube canal editar edicao gravar ao_vivo
 fr: video videos reel reels vues viral virale youtube chaine montage filmer en_direct
 it: video reel visualizzazion* virale virali youtube canale montaggio registr* diretta
 de: video videos reel reels aufrufe viral youtube kanal schnitt aufnehm* livestream
calendario | marketing educacion negocios | un calendario que se va llenando de citas | 2.4 | .3 .6 | -
 es: calendario agenda agendar planific* organiz* constancia todos_los_dias cada_dia semana semanas mes meses cita citas fecha fechas rutina
 en: calendar schedule* plan_your organize* consisten* every_day week weeks month months appointment* date dates routine
 pt: calendario agenda agendar planej* organiz* constancia todos_os_dias semana semanas mes meses consulta data rotina
 fr: calendrier agenda planifi* organis* tous_les_jours semaine* mois rendez_vous date routine
 it: calendario agenda pianific* organizz* ogni_giorno settiman* mese mesi appuntament* data routine
 de: kalender termin* plane* organisier* jeden_tag woche wochen monat monate datum routine
resena | marketing negocios comida | una opinión que enciende sus cinco estrellas | 2.3 | .12 .24 .36 .48 | -
 es: resena resenas opinion opiniones estrellas calificac* testimonio* recomend* satisf* calidad servicio_al_cliente
 en: review reviews rating* stars testimonial* recommend* satisf* quality customer_service
 pt: avaliac* opiniao opinioes estrelas depoimento* recomend* satisf* qualidade
 fr: avis etoiles note_de temoignage* recommand* satisf* qualite
 it: recension* opinion* stelle testimonianz* raccomand* soddisf* qualita
 de: bewertung* rezension* sterne empfehl* zufrieden* qualitat
campana | marketing | una campana que suena y enciende su aviso | 2.0 | .12 | -
 es: suscrib* activa_la_campana campanita campana recordatorio* alerta alertas avisar aviso
 en: subscri* bell reminder* alert alerts notify
 pt: inscrev* sininho lembrete* alerta alertas aviso
 fr: abonn* cloche rappel* alerte*
 it: iscriv* campanella promemoria avviso allerta
 de: abonnier* glocke erinnerung* alarm
chip | tecnologia | un chip de IA que enciende sus circuitos | 2.3 | .02 .36 | -
 es: inteligencia_artificial ia algoritmo* chip* procesador* tecnologia tecnologic* digital digitales futuro automatiz*
 en: artificial_intelligence ai algorithm* chip chips processor* technolog* digital future automat*
 pt: inteligencia_artificial ia algoritmo* chip* processador* tecnologi* digital futuro automatiz*
 fr: intelligence_artificielle ia algorithme* puce processeur* technolog* numerique futur automatis*
 it: intelligenza_artificiale ia algoritm* chip processor* tecnologi* digitale futuro automatizz*
 de: kunstliche_intelligenz ki algorithm* chip chips prozessor* technolog* digital* zukunft automatisier*
robot | tecnologia | un robot que despierta, sonríe y saluda | 2.3 | .3 | -
 es: robot robots asistente_virtual chatbot* bot bots maquina maquinas
 en: robot robots virtual_assistant chatbot* bot bots machine*
 pt: robo robos assistente_virtual chatbot* bot bots maquina*
 fr: robot robots assistant_virtuel chatbot* bot bots machine*
 it: robot assistente_virtuale chatbot* bot macchin*
 de: roboter virtuelle_assistent* chatbot* bot bots maschine*
laptop | tecnologia negocios | un portátil que se abre y escribe código | 2.3 | .15 .4 | -
 es: computadora* ordenador* laptop programa programar programacion software codigo pagina_web sitio_web desarroll* trabajo_remoto home_office
 en: computer* laptop* software code coding program* website* develop* remote_work
 pt: computador* notebook programa* software codigo site desenvolv* trabalho_remoto
 fr: ordinateur* portable_pc logiciel* code programm* site_web developp* teletravail
 it: computer portatile software codice programm* sito_web svilupp*
 de: computer laptop* software code programmier* webseite* entwickl* homeoffice
nube | tecnologia | una nube a la que suben los archivos | 2.2 | .2 | -
 es: nube subir_archivos respald* archivo archivos almacen* descarg* internet_de_las_cosas servidor*
 en: cloud upload* backup* file files storage download* server*
 pt: nuvem backup arquivo arquivos armazen* baixar servidor*
 fr: cloud nuage sauvegard* fichier* stockage telecharg* serveur*
 it: cloud nuvola backup file archivi* scaric* server
 de: cloud wolke sicherung* datei dateien speicher* herunterlad* server
escudo | tecnologia legal salud | un escudo con candado que para los ataques | 2.4 | .1 .61 .77 | -
 es: segur* proteg* proteccion contrasena* hacker* hackeo privacidad fraude estafa* virus defens* defender candado garantia*
 en: secur* protect* password* hacker* hacked privacy fraud scam* virus defend* defense lock guarantee* safe safety
 pt: segur* proteg* protecao senha* hacker* privacidade fraude golpe* virus defes* defender garantia*
 fr: secur* proteg* protection mot_de_passe hacker* confidentialite fraude arnaque* virus defen* garantie*
 it: sicur* protegg* protezion* password hacker* privacy frode truff* virus difes* difend* garanzi*
 de: sicher* schutz* passwort* hacker* datenschutz betrug* virus verteidig* garantie*
chat | tecnologia marketing | una pregunta a la IA y su respuesta escribiéndose | 2.5 | .18 .85 | -
 es: chatgpt prompt* preguntale pregunta preguntas respuesta* responde responder contesta conversacion* atencion_al_cliente chat
 en: chatgpt prompt* ask question* answer* reply replies respond* conversation* chat
 pt: chatgpt prompt* pergunta* resposta* responde* conversa* chat
 fr: chatgpt prompt* question* reponse* repond* conversation* discuter chat
 it: chatgpt prompt* domand* rispost* rispond* conversazion* chat
 de: chatgpt prompt* frage* antwort* gesprach* chat
enchufe | tecnologia construccion | dos enchufes que se juntan y sueltan chispas | 2.0 | .05 | -
 es: enchuf* cable cables corriente instalacion_electrica carga cargar cargador bateria
 en: plug plugs cable cables wiring charge charging charger battery
 pt: tomada cabo cabos carregar carregador bateria
 fr: prise cable cables charger chargeur batterie
 it: presa cavo cavi caricare caricabatterie batteria
 de: stecker kabel ladegerat aufladen akku
cerebro | tecnologia salud educacion | un cerebro cuyas conexiones se encienden | 2.4 | .3 .6 | nivel
 es: cerebro mente mental mentalidad memoria pensar piensa piensas concentr* neuron* psicolog* ansiedad estres
 en: brain mind mental mindset memory think thinking concentrat* neuron* psycholog* anxiety stress
 pt: cerebro mente mental mentalidade memoria pensar pensa concentr* neuron* psicolog* ansiedade estresse
 fr: cerveau esprit mental* memoire penser pense concentr* neuron* psycholog* anxiete stress
 it: cervello mente mentale mentalita memoria pensare pensa concentr* neuron* psicolog* ansia stress
 de: gehirn geist mental* gedachtnis denken denkst konzentr* neuron* psycholog* angst stress
corazon | salud familia | un corazón que pasa de línea plana a latir | 2.4 | .78 1.56 | nivel
 es: corazon corazones latido* cardiac* cardio presion_arterial infarto* circulacion salud saludable sano sana vida_sana
 en: heart hearts heartbeat* cardiac cardio blood_pressure health healthy wellness
 pt: coracao coracoes batimento* cardiac* pressao_arterial infarto* saude saudavel
 fr: coeur coeurs battement* cardiaque* tension_arterielle sante sain
 it: cuore cuori battit* cardiac* pressione_sanguigna salute sano sana
 de: herz herzen herzschlag* blutdruck gesundheit gesund*
pastilla | salud | una cápsula que se abre y suelta sus esferas | 2.2 | .1 | -
 es: pastilla* medicamento* medicina* capsula* vitamina* suplemento* antibiotico* farmacia dosis tratamiento* remedio*
 en: pill pills medication* medicine* capsule* vitamin* supplement* antibiotic* pharmacy dose treatment*
 pt: comprimido* remedio* medicament* capsula* vitamina* suplemento* antibiotico* farmacia dose tratamento*
 fr: pilule* medicament* comprime* capsule* vitamine* complement* antibiotique* pharmacie dose traitement*
 it: pillol* medicin* farmac* capsul* vitamin* integrator* antibiotic* dose cura
 de: tablette* pille* medikament* kapsel* vitamin* erganzungsmittel* antibiotik* apotheke dosis behandlung*
jeringa | salud belleza | una jeringa que empuja su líquido | 2.0 | .05 | -
 es: vacuna* inyecc* inyect* jeringa* botox acido_hialuronico anestesia insulina sangre
 en: vaccin* inject* syringe* botox filler* anesthesia insulin blood
 pt: vacina* injec* seringa* botox anestesia insulina sangue
 fr: vaccin* inject* piqure* seringue* botox anesthesie insuline sang
 it: vaccin* iniezion* siring* botox anestesia insulina sangue
 de: impf* spritze* botox betaubung insulin blut
diente | salud belleza | un diente al que un cepillo deja brillante | 2.4 | .3 1.05 | nivel
 es: diente dientes dental* dentista* muela* sonrisa* blanqueamiento cepill* ortodonc* brackets caries
 en: tooth teeth dental dentist* smile* whitening brush_your braces cavit*
 pt: dente dentes dental* dentista* sorriso* clareamento escov* aparelho_dentario carie*
 fr: dent dents dentaire* dentiste* sourire* blanchiment bross* carie*
 it: dente denti dentist* sorriso sorrisi sbiancament* spazzol* carie
 de: zahn zahne zahnarzt* lacheln aufhellung zahnspange karies
termometro | salud ambiente | un termómetro que sube hasta el rojo | 2.2 | .8 | num nivel
 es: fiebre temperatura* grados calor caliente termometro gripe resfriado
 en: fever temperature* degrees heat thermometer flu cold_season
 pt: febre temperatura* graus calor termometro gripe resfriado
 fr: fievre temperature* degres chaleur thermometre grippe rhume
 it: febbre temperatur* gradi calore termometro influenza raffreddore
 de: fieber temperatur* grad hitze thermometer grippe erkaltung
luna | salud familia | la luna dormida entre estrellas | 2.4 | .15 | -
 es: dormir duerme duermes sueno_profundo insomnio descans* noche noches acostar* siesta relaj*
 en: sleep* insomnia rest resting night nights bedtime nap relax*
 pt: dormir dorme sono insonia descans* noite noites soneca relax*
 fr: dormir dors sommeil insomnie repos* nuit nuits sieste relax*
 it: dormire dormi sonno insonnia ripos* notte notti rilass*
 de: schlaf* schlaflos* ausruhen nacht nachte erholung entspann*
pulmones | salud | unos pulmones que respiran | 2.4 | .5 | -
 es: respir* pulmon* aire oxigeno asma tos fumar cigarr* tabaco
 en: breath* lung* oxygen asthma cough* smoking cigarette* tobacco
 pt: respir* pulm* oxigenio asma tosse fumar cigarro* tabaco
 fr: respir* poumon* oxygene asthme toux fumer cigarette* tabac
 it: respir* polmon* ossigeno asma tosse fumare sigarett* tabacco
 de: atmen atme atmung lunge* sauerstoff asthma husten rauchen zigarette*
estetoscopio | salud | un estetoscopio que escucha un latido | 2.2 | .1 .8 | -
 es: doctor doctora doctores medico medica medicos hospital* clinica* consulta paciente* diagnostic* sintoma* enferm* chequeo cirugia
 en: doctor doctors physician* hospital* clinic* patient* diagnos* symptom* disease* checkup surgery nurse*
 pt: doutor doutora medico medica medicos hospital* clinica* paciente* diagnostic* sintoma* doenca* enferm* cirurgia
 fr: docteur medecin* hopita* clinique* patient* diagnost* symptome* malad* chirurgie infirm*
 it: dottore dottoressa medico medici ospedal* clinic* pazient* diagnos* sintom* malatti* chirurgia infermier*
 de: arzt arztin arzte krankenhaus* klinik* patient* diagnos* symptom* krankheit* operation*
auto | coches viajes | un auto que llega, frena y enciende sus luces | 2.3 | .22 .7 | viaja contable
 es: auto autos carro carros coche coches vehiculo* camioneta* automovil* manejar maneja conducir conduce
 en: car cars vehicle* truck trucks suv drive driving driver*
 pt: carro carros veiculo* caminhonete* automovel dirigir dirige
 fr: voiture* vehicule* camionnette* conduire conduis
 it: auto macchina_nuova veicol* furgone guidare guida
 de: auto autos wagen fahrzeug* fahren fahrer*
velocimetro | coches negocios tecnologia | un velocímetro que sube hasta el tope | 2.3 | .5 .95 | num nivel
 es: velocidad rapido rapida rapidos rapidez aceler* veloz potencia caballos_de_fuerza kilometros_por_hora turbo
 en: speed fast faster quick quickly accelerat* power horsepower miles_per_hour turbo
 pt: velocidade rapido rapida rapidez aceler* veloz potencia cavalos turbo
 fr: vitesse rapide* rapidement acceler* puissance chevaux turbo
 it: velocita veloce veloci rapido rapida acceler* potenza cavalli turbo
 de: geschwindigkeit schnell* beschleunig* leistung turbo
gasolina | coches finanzas | un surtidor que va llenando y sumando | 2.2 | .3 | num
 es: gasolina gasolinera* combustible diesel tanque litros galon* rendimiento_por_litro
 en: gas_station gasoline fuel* diesel gallon* mileage
 pt: gasolina posto_de combustivel diesel tanque litros
 fr: essence station_service carburant* diesel litres
 it: benzina benzinaio carburant* diesel litri
 de: benzin tankstelle* kraftstoff* diesel liter tanken
llanta | coches | una rueda que llega y aprieta sus tornillos | 2.2 | .25 .36 .47 .58 | -
 es: llanta llantas neumatico* rin rines rueda ruedas frenos frenar alineacion balanceo
 en: tire tires wheel wheels brake brakes braking alignment
 pt: pneu pneus roda rodas freio* frear alinhamento
 fr: pneu pneus roue roues frein* freiner
 it: gomma gomme pneumatic* ruota ruote fren*
 de: reifen rad rader bremse* felge*
motor | coches | un motor cuyos pistones trabajan | 2.3 | .1 | -
 es: motor motores mecanic* aceite_de afinacion servicio_de_auto refacciones taller_mecanico caja_de_cambios
 en: engine* motor mechanic* oil_change tune_up spare_parts transmission
 pt: motor motores mecanic* troca_de_oleo revisao pecas
 fr: moteur* mecanic* vidange pieces_detachees
 it: motore motori meccanic* cambio_olio ricambi
 de: motor* mechanik* olwechsel ersatzteil* getriebe
camino | coches viajes | un auto que avanza por la carretera entre montañas | 2.6 | - | -
 es: carretera* camino caminos ruta rutas viaje_por_carretera autopista* kilometro* recorrer recorrido
 en: road roads highway* route routes road_trip mile miles journey
 pt: estrada* caminho caminhos rota rotas rodovia* quilometro* percurso
 fr: route routes chemin autoroute* kilometre* trajet
 it: strada strade cammino percorso autostrad* chilometr*
 de: strasse strassen weg autobahn* strecke* kilometer reise_mit_dem_auto
semaforo | coches negocios | un semáforo que pasa a verde | 2.0 | .3 | -
 es: semaforo* luz_verde adelante arranca empieza empezar comienza comenzar alto_total
 en: traffic_light* green_light go_ahead start_now get_started begin
 pt: semaforo* sinal_verde comece comecar
 fr: feu_vert feux commence commencer demarrer
 it: semafor* via_libera iniziare inizia comincia
 de: ampel* grunes_licht anfangen beginne beginnen
lavado | coches | un auto que se llena de espuma y queda brillante | 2.4 | .6 1.1 | nivel
 es: lavado_de lavar lava encer* pulid* detallado limpieza_de_auto reluciente
 en: car_wash wash washing wax* polish* detailing
 pt: lavagem lavar polimento encer*
 fr: lavage laver polissage cire
 it: lavaggio lavare lucidatura cera
 de: autowasche waschen politur wachs
anillo | bodas | dos anillos que se encajan y un diamante que brilla | 2.4 | .06 .7 | -
 es: anillo* boda bodas casar* casamiento matrimonio compromiso comprometid* esposo esposa novia novio altar votos diamante* joya joyas joyeria
 en: ring rings wedding* marry married marriage engag* husband wife bride groom vows diamond* jewel*
 pt: anel aneis alianca casamento* casar* noivado noivo noiva esposo esposa votos diamante* joia*
 fr: bague* mariage* marier marie fianc* epoux epouse voeux diamant* bijou*
 it: anello anelli matrimoni* nozze sposar* sposi sposa sposo fidanzat* diamant* gioiell*
 de: ring ringe hochzeit* heirat* ehe braut brautigam ehemann ehefrau diamant* schmuck
ramo | bodas | un ramo cuyas flores se abren una a una | 2.3 | .3 | -
 es: flor flores ramo ramos rosa rosas florist* arreglo_floral floral primavera
 en: flower* bouquet* rose roses florist* floral spring_time blossom*
 pt: flor flores buque rosas florist* floral primavera
 fr: fleur* bouquet* roses fleurist* floral* printemps
 it: fiore fiori bouquet rose fiorist* floreal* primavera
 de: blume* blumenstrauss rosen florist* fruhling
pastel | bodas comida | un pastel que se arma piso a piso con sus velas | 2.3 | .24 .4 | contable
 es: pastel pasteles cumpleanos aniversario* tarta reposteria postre postres chocolate dulce dulces panaderia
 en: cake cakes birthday* anniversar* dessert* pastry chocolate sweet sweets bakery
 pt: bolo bolos aniversario* sobremesa* confeitaria chocolate doce doces padaria
 fr: gateau* anniversaire* dessert* patisserie chocolat boulangerie
 it: torta torte compleann* anniversari* dolce dolci dessert pasticceria cioccolat*
 de: kuchen torte* geburtstag* jubilaum nachtisch dessert* schokolade backerei
invitacion | bodas | un sobre que se abre y saca la invitación | 2.3 | .1 | texto
 es: invitacion* invitado* invitar invito te_invito sobre_cerrado guarda_la_fecha lista_de_invitados
 en: invitation* invite* guest guests save_the_date rsvp
 pt: convite* convidad* convidar te_convido
 fr: invitation* invite* inviter faire_part
 it: invito inviti invitat* partecipazion*
 de: einladung* einlad* gaste gast
arco | bodas | un arco que se llena de flores sobre el pasillo | 2.4 | .2 .4 | -
 es: ceremonia* decoracion* decorar iglesia salon_de_eventos recepcion montaje evento eventos
 en: ceremony ceremonies decor* church venue* reception event events
 pt: cerimonia* decorac* igreja salao recepcao evento eventos
 fr: ceremonie* decor* eglise salle_de reception evenement*
 it: cerimoni* decor* chiesa ricevimento evento eventi
 de: zeremonie* trauung dekor* kirche empfang veranstaltung*
bola_disco | bodas | una bola de espejos que gira y reparte luces | 2.4 | .1 .5 | -
 es: fiesta fiestas bailar baile bailes musica dj concierto* festival* disco cancion canciones ritmo banda antro
 en: party parties dance dancing music dj concert* festival* disco song songs band club nightlife
 pt: festa festas dancar danca* musica dj show_de festival* cancao cancoes banda balada
 fr: fete fetes danser danse* musique dj concert* festival* chanson* soiree
 it: festa feste ballare ballo musica dj concert* festival canzon* discoteca
 de: party partys feier tanzen tanz musik dj konzert* festival* lied lieder
globos | bodas familia | un racimo de globos que sube entre papelitos | 2.3 | .1 | num
 es: globo globos feliz felices felicidad felicidades quinceanera* quince_anos infantil piñata
 en: balloon* happy happiness congratulations sweet_sixteen kids_party
 pt: balao baloes feliz felizes felicidade parabens
 fr: ballon* heureu* bonheur felicitations
 it: palloncin* felice felici felicita auguri
 de: ballon* gluck glucklich* gluckwunsch*
regalo | bodas negocios marketing | un regalo que se abre y suelta luz | 2.2 | .05 | -
 es: regalo* regalar sorpresa* sorprend* gratis gratuito gratuita descuento* oferta ofertas promocion_especial navidad bono
 en: gift* surpris* free discount* offer offers christmas bonus present_for
 pt: presente* surpres* gratis gratuito desconto* oferta* natal brinde_gratis bonus
 fr: cadeau* surpris* gratuit* reduction* offre offres noel bonus
 it: regalo regali sorpres* gratis gratuit* sconto sconti offert* natale bonus
 de: geschenk* uberrasch* kostenlos gratis rabatt* angebote weihnacht* bonus
labial | belleza | un labial que sube y pinta su trazo | 2.2 | .12 | -
 es: labial* labios maquilla* cosmetic* base_de_maquillaje rubor sombras gloss
 en: lipstick* lips makeup cosmetic* foundation blush eyeshadow gloss
 pt: batom labios maquia* cosmetic* blush sombra_de gloss
 fr: rouge_a_levres levres maquill* cosmetique* blush gloss
 it: rossetto labbra trucc* cosmetic* fard gloss
 de: lippenstift* lippen schmink* makeup kosmetik* rouge gloss
crema | belleza salud | un tarro de crema que recibe su gota y brilla | 2.3 | .3 .5 | -
 es: crema cremas piel skincare hidratante* humectante* arrugas acne mascarilla* protector_solar serum colageno rostro
 en: cream creams skin skincare moisturiz* wrinkle* acne face_mask sunscreen serum collagen
 pt: creme cremes pele skincare hidratante* rugas acne mascara_facial protetor_solar serum colageno rosto
 fr: creme cremes peau skincare hydratant* rides acne masque_visage serum collagene
 it: crema creme pelle skincare idratant* rughe acne siero collagene viso
 de: creme cremes haut hautpflege feuchtigkeits* falten akne sonnencreme serum kollagen
unas | belleza | unas uñas que se pintan una a una | 2.3 | .24 .44 .64 .84 | -
 es: una_postiza unas_acrilicas manicur* pedicur* esmalte* gelish acrilicas
 en: nails nail manicur* pedicur* polish_color gel_nails acrylic*
 pt: unhas unha manicur* pedicur* esmalte*
 fr: ongle* manucur* vernis
 it: unghie unghia manicur* smalto
 de: nagel nagellack manikure manicur* fingernagel
secador | belleza | un secador que alisa el cabello | 2.3 | .1 | -
 es: cabello* pelo peinad* peinar secador* alisad* alaciad* estilista* salon_de_belleza shampoo tinte keratina
 en: hair hairstyle* hairdryer straighten* stylist* beauty_salon shampoo dye keratin
 pt: cabelo* penteado* secador* alisa* salao_de_beleza shampoo tintura queratina
 fr: cheveu* coiffure* coiff* seche_cheveux lissage shampoing keratine
 it: capell* pettinatur* asciugacapelli parrucchier* shampoo tinta cheratina
 de: haar haare frisur* fohn* friseur* shampoo farbung keratin
espejo | belleza familia | un espejo con luces que enseña a alguien más guapo | 2.4 | .4 | nivel
 es: espejo* belleza bella bello guapa guapo hermosa* autoestima amor_propio look cambio_de_imagen antes_y_despues
 en: mirror* beauty beautiful gorgeous self_esteem self_love look makeover before_and_after
 pt: espelho* beleza bela linda lindo autoestima amor_proprio visual antes_e_depois
 fr: miroir* beaute belle beau magnifique estime_de_soi look avant_apres
 it: specchi* bellezza bella bello autostima look prima_e_dopo
 de: spiegel* schonheit schon* selbstwert* look vorher_nachher
rimel | belleza | un ojo cuyas pestañas crecen con el rímel | 2.2 | .5 | -
 es: rimel pestana* ceja cejas mirada ojos delineador microblading
 en: mascara eyelash* lashes eyebrow* brows eyes eyeliner microblading
 pt: rimel cilio cilios sobrancelha* olhar olhos delineador
 fr: mascara cils sourcil* regard yeux eyeliner
 it: mascara ciglia sopraccigli* sguardo occhi eyeliner
 de: wimpern* mascara augenbraue* blick augen eyeliner
perfume | belleza | un perfume que se rocía | 2.1 | .8 | -
 es: perfume* fragancia* aroma aromas olor huele colonia
 en: perfume* fragrance* scent* smell* cologne
 pt: perfume* fragranc* aroma* cheiro colonia
 fr: parfum* fragrance* odeur* senteur*
 it: profum* fragranz* aroma odore
 de: parfum* duft dufte geruch
tijeras | belleza | unas tijeras que cortan el cabello | 2.2 | .42 .84 | -
 es: corte_de_cabello corte_de_pelo barberia barbero barba tijera* recort* costura moda ropa vestido vestidos
 en: haircut barber* beard scissors trim sewing fashion clothes dress dresses
 pt: corte_de_cabelo barbearia barbeiro barba tesoura* costura moda roupa vestido*
 fr: coupe_de_cheveux barbier barbe ciseaux couture mode vetement* robe
 it: taglio_di_capelli barbiere barba forbici cucito moda vestit*
 de: haarschnitt friseurschere bart schere nahen mode kleidung kleid
barra | fitness | una barra que se carga de discos y sube | 2.5 | .17 .42 | nivel
 es: pesas peso_muerto levantar levanta sentadilla* press gimnasio* gym fuerza entren* repeticiones series crossfit
 en: weights deadlift* lift lifting squat* bench gym gyms strength train training workout* reps sets crossfit
 pt: peso_morto levantar agachamento* supino academia* musculacao forca trein* repeticoes series crossfit
 fr: halteres souleve soulever squat* salle_de_sport musculation force entrain* repetitions series crossfit
 it: pesi stacco sollev* squat palestra forza allen* ripetizioni serie crossfit
 de: gewichte kreuzheben heben kniebeuge* fitnessstudio* gym kraft train* wiederholungen crossfit
mancuerna | fitness | un brazo que se flexiona con su mancuerna | 2.3 | .5 | -
 es: musculo* biceps brazo brazos mancuerna* tonific* masa_muscular hipertrofia fuerte fuertes
 en: muscle* biceps arm arms dumbbell* toned bulk hypertrophy strong stronger
 pt: musculo* biceps braco bracos halter* massa_muscular hipertrofia forte fortes
 fr: muscle* biceps bras haltere* prise_de_masse fort forts
 it: muscol* bicipiti braccio braccia manubri* massa_muscolare forte forti
 de: muskel* bizeps arm arme hantel* muskelaufbau stark starker
corredor | fitness | alguien que corre | 2.3 | .1 | viaja
 es: correr corre corriendo corredor* maraton* carrera_de cinco_kilometros trotar cardio_diario caminar ejercicio* deporte* deportista*
 en: run running runner* marathon* jog jogging walk walking exercise* sport sports athlete*
 pt: correr corrida* corredor* maratona* caminhar caminhada exercicio* esporte* atleta*
 fr: courir course_a_pied coureur* marathon* marcher exercice* sport sportif*
 it: correre corsa corridore maratona camminare eserciz* sport atlet*
 de: laufen rennen laufer* marathon* joggen ubung* sport sportler*
cronometro | fitness educacion negocios | un cronómetro que corre | 2.2 | .1 | num
 es: minuto* segundos hora horas tiempo cronometro reloj puntual* tarde_o_temprano plazo a_tiempo intervalo*
 en: minute* seconds hour hours time timer stopwatch clock on_time deadline* interval*
 pt: minuto* segundos hora horas tempo cronometro relogio prazo intervalo*
 fr: minute* secondes heure heures temps chronometre montre delai intervalle*
 it: minut* secondi ora ore tempo cronometro orologio scadenza
 de: minute* sekunden stunde stunden zeit stoppuhr uhr frist
batido | fitness comida salud | un vaso mezclador que se agita y suma proteína | 2.3 | .5 1.0 | -
 es: proteina* batido* licuado* creatina suplementacion nutri* aliment* dieta dietas macros
 en: protein* shake* smoothie* creatine nutri* diet diets macros feeding
 pt: proteina* vitamina_de shake* creatina nutri* aliment* dieta dietas macros
 fr: proteine* shake* smoothie* creatine nutri* aliment* regime* macros
 it: protein* frullat* creatina nutri* aliment* dieta diete
 de: protein* eiweiss* shake* smoothie* kreatin ernahrung* diat*
bascula | fitness salud | una báscula cuya aguja baja | 2.4 | .7 | num nivel
 es: bajar_de_peso perder_peso adelgaz* bascula kilos kilo libras_menos peso_ideal obesidad sobrepeso talla
 en: lose_weight weight_loss losing_weight scale_down pounds kilos obesity overweight slim*
 pt: perder_peso emagrec* balanca_digital quilos quilo obesidade sobrepeso
 fr: perdre_du_poids maigrir kilos kilo obesite surpoids minceur
 it: perdere_peso dimagrir* chili chilo obesita sovrappeso
 de: abnehmen gewicht_verlieren kilo kilos ubergewicht
calorias | fitness comida | una llama que quema calorías | 2.2 | .1 | -
 es: caloria* quemar quema quemas grasa metabolismo fuego ardiente intens* sudar sudor motivacion
 en: calorie* burn burning fat metabolism fire intense intensity sweat* motivation
 pt: caloria* queimar queima gordura metabolismo fogo intens* suar suor motivacao
 fr: calorie* bruler brule graisse metabolisme feu intens* transpir* motivation
 it: calori* bruciare brucia grasso metabolismo fuoco intens* sudare motivazione
 de: kalorie* verbrenn* fett stoffwechsel feuer intensiv* schwitzen motivation
trofeo | fitness negocios educacion | una copa que cae entre papelitos | 2.4 | .1 | num
 es: ganar gana ganamos ganador* campeon* premio* trofeo* medalla* victoria* logro* lograr lograste competencia* mejor_del
 en: win wins won winner* winning champion* prize* award* trophy trophies medal* victory achiev* competition* number_one
 pt: ganhar ganhou vencer vencedor* campea* premio* trofeu* medalha* vitoria* conquist* competic*
 fr: gagner gagne gagnant* champion* prix_du trophee* medaille* victoire* reussite* competition*
 it: vincere vinto vincitor* campion* premio premi trofe* medagli* vittori* traguardo competizion*
 de: gewinnen gewonnen gewinner* meister* preis_fur trophae* medaille* sieg siege wettbewerb*
avion | viajes | un avión que va de un lugar a otro | 2.4 | - | viaja
 es: viaj* vuelo* volar volamos avion aviones aeropuerto* turis* destino* aerolinea*
 en: travel* flight* fly flying plane planes airport* trip trips touris* destination* airline*
 pt: viaj* viagem viagens voo voos voar aviao aeroporto* turis* destino* companhia_aerea
 fr: voyag* vol vols voler avion* aeroport* touris* destination*
 it: viagg* volo voli volare aereo aerei aeroport* turis* destinazion* meta_turistica
 de: reise* flug fluge fliegen flugzeug* flughafen touris* reiseziel* urlaub
maleta | viajes | una maleta que recibe sus pegatinas | 2.4 | .12 .28 .44 .6 | contable
 es: maleta* equipaje empacar empaca mochila* vacacion* hacer_maletas
 en: suitcase* luggage pack packing backpack* vacation* holiday*
 pt: mala malas bagagem arrumar_mala mochila* ferias
 fr: valise* bagage* sac_a_dos vacances
 it: valigi* bagagli* zaino vacanz*
 de: koffer gepack packen rucksack* ferien
pasaporte | viajes legal | un pasaporte que recibe su sello | 2.3 | .1 | lugar
 es: pasaporte* visa visas migra* frontera* embajada* extranjero* ciudadania nacionalidad residencia_legal
 en: passport* visa visas immigra* migrat* border* embassy abroad citizenship green_card
 pt: passaporte* visto vistos migra* imigra* fronteira* embaixada exterior cidadania
 fr: passeport* visa visas migra* immigr* frontiere* ambassade etranger citoyennete
 it: passaport* visto visti migra* immigr* frontier* ambasciata estero cittadinanza
 de: reisepass visum visa migrat* einwander* grenze* botschaft ausland staatsburger*
playa | viajes | una playa con su palmera, su sol y sus olas | 2.4 | .14 | -
 es: playa* costa_del isla islas paraiso caribe verano sol bronce* resort surf
 en: beach* coast island* paradise caribbean summer sun sunny tan resort surf
 pt: praia* costa ilha ilhas paraiso caribe verao sol resort surfe
 fr: plage* cote_d ile iles paradis caraibes ete soleil bronz*
 it: spiaggi* costa isola isole paradiso caraibi estate sole abbronz*
 de: strand* kuste insel* paradies karibik sommer sonne
montana | viajes fitness | una montaña a cuya cima llega una bandera | 2.4 | .16 | nivel
 es: montana* cima cumbre volcan* escalar escala senderismo reto retos desafio* aventura* superar superarte sierra
 en: mountain* summit peak volcano* climb* hik* challenge* adventure* overcome
 pt: montanha* cume vulcao* escalar trilha desafio* aventura* superar
 fr: montagne* sommet volcan* grimper randonn* defi defis aventure* surmonter
 it: montagn* vetta cima vulcan* scalare escursion* sfid* avventur* superare
 de: berg berge gipfel vulkan* klettern wandern herausforderung* abenteuer uberwinden
brujula | viajes educacion | una brújula que busca su norte | 2.2 | .4 | -
 es: brujula orienta* rumbo guia_de explora* direccion_correcta proposito
 en: compass orientat* explor* guide_to right_direction purpose
 pt: bussola orienta* rumo explora* proposito
 fr: boussole orient* explor* cap_sur
 it: bussola orient* esplor* scopo
 de: kompass orientier* erkund* richtung zweck
camara | viajes bodas marketing | una cámara que dispara y saca la foto | 2.3 | .16 .6 | -
 es: foto fotos fotograf* camara* retrato* sesion_de_fotos capturar captura selfie*
 en: photo photos photograph* camera* portrait* photoshoot capture picture pictures selfie*
 pt: foto fotos fotograf* camera* retrato* ensaio_fotografico capturar selfie*
 fr: photo photos photograph* appareil_photo portrait* seance_photo capturer selfie*
 it: foto fotograf* macchina_fotografica ritratt* servizio_fotografico catturare selfie
 de: foto fotos fotograf* kamera* portrat* fotoshooting selfie*
hotel | viajes | un hotel que enciende sus ventanas y sus estrellas | 2.3 | .12 .5 | -
 es: hotel hoteles hospedaje hosped* airbnb alojamiento hostal cabana* suite
 en: hotel hotels accommodation* airbnb lodging hostel cabin* suite
 pt: hotel hoteis hospedagem hosped* pousada* airbnb chale* suite
 fr: hotel hotels hebergement* auberge* airbnb chalet* suite
 it: hotel albergo alberghi alloggi* ostello airbnb suite
 de: hotel hotels unterkunft* airbnb herberge* suite
mazo | legal | un mazo de juez que golpea | 2.2 | .52 | -
 es: sentencia* veredicto* fallo_a_favor condena* culpable* inocente* audiencia* corte_suprema penal delito*
 en: verdict* sentenc* ruling guilty innocent hearing* supreme_court criminal crime*
 pt: sentenca* veredito* condena* culpad* inocente* audiencia* crime* penal
 fr: verdict* sentence* condamn* coupable* innocent* audience* crime* penal
 it: sentenz* verdett* condann* colpevol* innocent* udienz* crimin* penale reato
 de: urteil* verurteil* schuldig* unschuldig* anhorung* straftat* strafrecht
paraguas | legal familia | un paraguas que se abre sobre una familia mientras llueve | 2.5 | .1 | -
 es: seguro_de seguros aseguradora* cobertura* poliza* cubre amparo tranquilidad respaldo imprevisto* accidente*
 en: insurance insured insurer* coverage policy policies covers peace_of_mind unexpected accident*
 pt: seguro_de seguros seguradora* cobertura* apolice* cobre tranquilidade imprevisto* acidente*
 fr: assurance* assureur* couverture* police_d couvre tranquillite imprevu* accident*
 it: assicura* copertura polizz* copre tranquillita imprevist* incident*
 de: versicher* deckung police abgesichert unerwartet* unfall unfalle
tribunal | legal | un edificio con columnas que se levanta | 2.2 | .1 | -
 es: gobierno* congreso constitucion institucion* politic* elecciones presidente* ministerio* municipal* estado_de
 en: government* congress constitution institution* politic* election* president* ministry city_hall
 pt: governo* congresso constituicao instituic* politic* eleic* presidente* ministerio* prefeitura
 fr: gouvernement* congres constitution* institution* politique* election* president* ministere* mairie
 it: govern* congresso costituzion* istituzion* politic* elezion* president* minister* comune_di
 de: regierung* kongress verfassung* institution* politik* wahl wahlen prasident* ministerium rathaus
expediente | legal negocios | una carpeta de la que salen papeles y recibe su sello | 2.4 | .1 .2 .6 | texto
 es: expediente* caso casos carpeta* archivar informe* reporte* prueba_de historial historia_clinica
 en: case_file cases folder* report reports record records paperwork_for medical_history
 pt: processo processos pasta* relatorio* arquivar historico
 fr: dossier* cas rapport* archiver antecedents
 it: fascicol* caso casi cartell* relazion* archiviare
 de: akte akten fall falle ordner bericht* archiv*
alto | legal salud | una señal de alto con una mano | 2.0 | .22 | -
 es: detente cuidado peligro* prohibid* error errores evita evitar no_hagas advertencia riesgo* jamas_hagas basta
 en: stop warning danger* forbidden mistake mistakes avoid never_do risk risks beware
 pt: pare cuidado perigo* proibid* erro erros evite evitar risco* alerta_de
 fr: arretez stop attention danger* interdit* erreur erreurs evite eviter risque*
 it: fermati attenzione pericol* vietat* errore errori evita evitare rischi*
 de: stopp achtung gefahr* verboten* fehler vermeide vermeiden risiko* vorsicht
sellado | legal negocios | un sello que cae y aprueba | 2.1 | .1 | texto
 es: aprob* autoriz* validado valid* registrad* patente* licencia* permiso* cumpl* listo oficial
 en: approv* authoriz* validat* registered patent* license* permit* complian* official done_deal
 pt: aprovad* autoriz* valid* registrad* patente* licenca* permiss* oficial
 fr: approuv* autoris* valid* enregistr* brevet* licence_de permis officiel*
 it: approvat* autorizz* valid* registrat* brevett* licenz* permess* ufficial*
 de: genehmig* zugelass* bestatigt patent* lizenz* erlaubnis offiziell*
abrazo | familia | dos personas que se abrazan y de ahí sale un corazón | 2.4 | .12 | -
 es: abraz* amor amar amo te_quiero carino pareja* amig* amistad juntos unidos perdon* gracias apoyo apoyar te_amo
 en: hug* love loves loving couple* friend* friendship together forgive* thank_you support*
 pt: abrac* amor amar amo carinho casal amig* amizade juntos unidos perdo* obrigad* apoio apoiar
 fr: calin* amour aimer aime tendresse couple* ami amis amitie ensemble pardon* merci soutien soutenir
 it: abbracc* amore amare amo affetto coppi* amic* amicizia insieme perdon* grazie sostegno
 de: umarm* liebe lieben liebst paar* freund* freundschaft gemeinsam zusammen verzeih* danke unterstutz*
album | familia bodas viajes | tres fotos de familia que caen una sobre otra | 2.4 | .16 .32 | -
 es: recuerdo* recordar memorias momento momentos album historia historias infancia ninez nostalgia
 en: memory memories remember* moment moments album story stories childhood nostalgia
 pt: lembranc* lembrar memorias momento* album historia* infancia saudade*
 fr: souvenir* moment moments album histoire* enfance nostalgie
 it: ricord* moment* album storia storie infanzia nostalgia
 de: erinner* moment momente album geschichte* kindheit nostalgie
bebe | familia salud | una cuna que se mece con su móvil | 2.5 | - | -
 es: bebe bebes embarazo embarazada* recien_nacido maternidad mama_primeriza parto nacimiento nacio panal*
 en: baby babies pregnan* newborn* maternity birth born diaper*
 pt: bebe bebes gravidez gravida* recem_nascido maternidade parto nascimento nasceu fralda*
 fr: bebe bebes grossesse enceinte* nouveau_ne maternite naissance accouch*
 it: neonat* gravidanza incinta maternita parto nascita nato bebe
 de: baby babys schwanger* neugeboren* geburt geboren mutterschaft
esperanza | familia salud | una nube que llueve y se abre al sol y al arcoíris | 2.7 | .6 .75 | nivel
 es: esperanza* superar superaste triste tristeza dificil dificiles llorar depresion optimis* animo mejora mejorar sonar suenos
 en: hope* overcame sad sadness hard_times difficult crying depress* optimis* cheer_up better_days dream dreams
 pt: esperanca* superar triste* dificil dificeis chorar depressao otimis* animo sonho sonhos
 fr: espoir* triste* difficile* pleurer depress* optimis* courage reve reves
 it: speranz* triste tristezza difficil* piangere depress* ottimis* coraggio sogno sogni
 de: hoffnung* traurig* schwierig* weinen depress* optimis* mut traum traume
vela | familia bodas | una vela que se enciende y da calor | 2.4 | .15 | -
 es: vela velas paz fe oracion* orar dios espiritu* medita* calma silencio homenaje alma
 en: candle* peace faith pray* god spirit* meditat* calm silence tribute soul
 pt: vela velas paz fe oracao orar deus espirit* medita* calma silencio alma
 fr: bougie* paix foi priere* prier dieu spirituel* medit* calme silence ame
 it: candel* pace fede preghier* pregare dio spirit* medit* calma silenzio anima
 de: kerze* frieden glaube* gebet* beten gott spirit* meditat* ruhe stille seele
perro | familia | un perro que mueve la cola | 2.3 | .3 | -
 es: perro perros perrito* perra mascota* cachorro* canino*
 en: dog dogs puppy puppies pet pets canine*
 pt: cachorro* cao caes pet pets canino*
 fr: chien* chiot* animal_de_compagnie canin*
 it: cane cani cucciol* animale_domestico canin*
 de: hund hunde welpe* haustier* hundchen
familia | familia inmobiliaria legal | una familia que se junta bajo un techo | 2.4 | .16 .5 | -
 es: familia* familiar* hijo hijos hija hijas mama papa madre padre padres abuel* herman* nino ninos
 en: family families son sons daughter* mom dad mother father parents grand* brother* sister* child children kids
 pt: familia* filho filhos filha filhas mae pai pais avo avos irma* crianca*
 fr: famille* fils fille filles maman papa mere pere parents grands_parents frere* soeur* enfant*
 it: famigli* figlio figli figlia mamma papa madre padre genitori nonn* fratell* sorell* bambin*
 de: familie* sohn tochter mama papa mutter vater eltern grosseltern bruder schwester kind kinder
carta | familia | una carta de amor que se escribe | 2.6 | .2 .5 .92 | -
 es: carta_de cartas_de escribir escribi escribio escribo poema* diario_personal despedida palabras_de
 en: letter letters write wrote writing poem* diary farewell
 pt: carta_de escrever escrevi escreveu poema* diario despedida
 fr: lettre lettres ecrire ecrit poeme* journal_intime adieu
 it: lettera lettere scrivere scritto poesi* diario addio
 de: brief briefe schreiben schrieb gedicht* tagebuch abschied
grua | construccion inmobiliaria | una grúa que coloca una viga en un edificio | 2.4 | .35 .57 .79 | -
 es: construccion* construir construye construimos constructora* obra obras grua* desarrollo_inmobiliario infraestructura viga*
 en: construct* build building_a built builder* crane* infrastructure beam*
 pt: construc* construir constroi construtora* obra obras guindaste* infraestrutura viga*
 fr: construction* construire batir chantier* grue* infrastructure* poutre*
 it: costru* cantier* gru infrastruttur* trave
 de: bauen baut gebaut baustelle* bau kran krane infrastruktur* trager
ladrillos | construccion | un muro que se levanta ladrillo a ladrillo | 2.4 | .3 .6 .9 | nivel crece
 es: ladrillo* muro muros pared paredes bloque bloques albanil* cimiento* estructura* paso_a_paso_se
 en: brick* wall walls block blocks mason* foundation* structure* step_by_step
 pt: tijolo* muro muros parede paredes bloco blocos pedreiro* alicerce* estrutura*
 fr: brique* mur murs bloc blocs macon* fondation* structure*
 it: matton* muro muri parete pareti blocc* murator* fondament* struttur*
 de: ziegel* mauer* wand wande block blocke maurer* fundament* struktur*
martillo | construccion | un martillo que clava un clavo en tres golpes | 2.1 | .44 .88 | -
 es: martill* clavo clavos carpinter* repara* reparacion* arreglar arregla mueble muebles madera
 en: hammer* nail_it carpent* repair* fix fixing fixed furniture wood
 pt: martel* prego pregos carpint* marcen* repar* consert* movel moveis madeira
 fr: marteau clou clous menuis* charpent* repar* meuble* bois
 it: martell* chiod* falegnam* ripara* riparazion* mobil* legno
 de: hammer nagel_ein tischler* schreiner* reparier* mobel holz
rodillo | construccion belleza | un rodillo que pinta una pared | 2.5 | .33 .66 .95 | nivel
 es: pintar pintura pinturas pinta remodel* renovar renovacion* decoracion_de_interiores color colores tono tonos
 en: paint painting remodel* renovat* interior_design color colors colour*
 pt: pintar pintura* tinta reform* renovar cor cores decoracao_de_interiores
 fr: peindre peinture* renov* decoration_interieure couleur*
 it: dipingere pittura vernice ristruttur* rinnov* colore colori
 de: streichen farbe farben renovier* renovierung* inneneinrichtung
metro | construccion inmobiliaria | una cinta métrica que se estira con su medida | 2.2 | .68 | num
 es: medir medida medidas metros centimetros cinta_metrica largo ancho dimension*
 en: measure* measurement* meters feet inches tape_measure length width dimension*
 pt: medir medida medidas metros centimetros largura comprimento dimenso*
 fr: mesur* metres centimetres longueur largeur dimension*
 it: misur* metri centimetri lunghezza larghezza dimension*
 de: messen mass masse meter zentimeter lange breite abmessung*
casco | construccion legal | un casco de obra que cae en su sitio | 2.0 | .1 | -
 es: casco* arquitect* ingeniero* ingeniera* contratista* seguridad_industrial trabajador_de
 en: helmet* hard_hat architect* engineer engineers contractor*
 pt: capacete* arquitet* engenheir* empreiteir*
 fr: casque* architect* ingenieur* entrepreneur_en_batiment
 it: casco caschi architett* ingegner* appaltator*
 de: helm helme architekt* bauingenieur* bauunternehmer*
mezcladora | construccion | una mezcladora que gira y vierte el cemento | 2.4 | .35 | -
 es: cemento concreto mezcla mezclar hormigon piso pisos losa*
 en: cement concrete_mix mix mixing pour_the_concrete slab*
 pt: cimento concreto_armado misturar mistura piso laje*
 fr: ciment beton melang* dalle*
 it: cemento calcestruzzo mescol* pavimento
 de: zement beton misch* estrich
herramientas | construccion coches negocios | una caja de la que saltan las herramientas | 2.2 | .2 .29 .38 | -
 es: herramienta* kit instalar instala mantenimiento plomer* electricista* tecnico tecnicos servicio_tecnico
 en: tool tools toolbox kit install* maintenance plumb* electrician* technician*
 pt: ferramenta* kit instalar manutencao encanador* eletricista* tecnico tecnicos
 fr: outil* kit install* entretien plombier* electricien* technicien*
 it: attrezz* strument* kit install* manutenzion* idraulic* elettricist* tecnic*
 de: werkzeug* kit installier* wartung klempner* elektriker* techniker*
gato | mascotas familia | un gato que cae de pie y juega con su ovillo | 2.3 | .4 | -
 es: gato gatos gata gatita gatito gatitos felino* arenero maullido*
 en: cat cats kitten kittens kitty feline* litter meow
 pt: gato gatos gata gatinho* felino* miado*
 fr: chat_noir chaton* minou felin* litiere miaul*
 it: gatto gatti gattino gattini felin* lettiera miagol*
 de: katze katzen katzchen kater miau* katzenklo
huella | mascotas | huellas que caminan hasta una grande que se planta | 2.2 | .35 | -
 es: mascota mascotas animal animales huella* adopta adoptar adopcion rescat* refugio_de_animales peludo* perruno
 en: pet pets animal animals paw paws adopt adoption rescue* shelter furry
 pt: pet pets animal animais pata patas patinha* adot* adocao resgat* abrigo
 fr: animal animaux patte pattes adopter adoption refuge sauvetage
 it: animale animali zampa zampe adottare adozione rifugio
 de: haustier* tier tiere pfote* adoptier* tierheim rettung
croquetas | mascotas | un plato de mascota que se llena de croquetas | 2.2 | .4 | -
 es: croqueta* alimento_para_perro* comida_para_perro* comida_para_gato* pienso premios_para bocadillo*
 en: kibble dog_food cat_food pet_food treats
 pt: racao petisco* comida_para_cachorro
 fr: croquette* friandise* patee
 it: crocchett* mangime bocconcin*
 de: trockenfutter hundefutter katzenfutter tierfutter leckerli*
hueso | mascotas salud | un hueso que gira en el aire y cae con su lazo | 2.0 | .1 | -
 es: hueso huesos esqueleto osteoporosis fractura* calcio
 en: bone bones skeleton osteoporosis fracture* calcium
 pt: osso ossos esqueleto osteoporose fratura* calcio
 fr: os squelette osteoporose fracture* calcium
 it: osso ossa scheletro osteoporosi frattur* calcio
 de: knochen skelett osteoporose bruch calcium
pecera | mascotas | un pez que nada en su pecera | 2.4 | - | -
 es: pez peces pecera* acuario* pescado_dorado pescadito*
 en: goldfish fishbowl aquarium* fish_tank
 pt: peixinho* aquario* peixe_dourado
 fr: poisson_rouge aquarium* bocal
 it: pesciolin* acquario pesce_rosso
 de: goldfisch* aquarium fische
collar | mascotas | un collar que se abrocha y su placa se balancea | 2.1 | .1 | -
 es: collar collares correa* paseo_con placa_de adiestra* entrenar_a_tu_perro veterinari*
 en: collar collars leash* dog_tag dog_training vet veterinar*
 pt: coleira* guia_de adestra* veterinari*
 fr: collier* laisse* dressage veterinaire*
 it: collare guinzaglio addestra* veterinari*
 de: halsband leine hundetraining tierarzt*
iglesia | espiritu bodas | una iglesia que se levanta y suena su campana | 2.4 | .3 | -
 es: iglesia* parroquia templo* misa* catedral* sacerdote* pastor_de bautiz* congregacion
 en: church* parish temple* mass_on cathedral* priest* pastor* baptis* baptiz* congregation
 pt: igreja* paroquia templo* missa* catedral* padre_da pastor_da batiz* congregacao
 fr: eglise* paroisse temple* messe cathedrale* pretre* pasteur* bapteme*
 it: chiesa chiese parrocchia tempio messa cattedrale prete pastore battesim*
 de: kirche* gemeinde tempel messe dom priester pfarrer* taufe*
escritura | espiritu | un libro sagrado que se abre y de él sale la luz | 2.4 | .1 | -
 es: biblia* evangelio* versiculo* salmo* escrituras palabra_de_dios jesus cristo cristian* proverbio*
 en: bible* gospel* verse* psalm* scripture* word_of_god jesus christ christian* proverb*
 pt: biblia* evangelho* versiculo* salmo* escrituras palavra_de_deus jesus cristo crist*
 fr: bible* evangile* verset* psaume* ecritures parole_de_dieu jesus christ chretien*
 it: bibbia vangelo versett* salmo salmi scritture parola_di_dio gesu cristo cristian*
 de: bibel* evangelium vers psalm* heilige_schrift wort_gottes jesus christus christ*
oracion | espiritu familia | unas manos que se juntan a orar | 2.3 | .1 | -
 es: oracion* orar ora oremos rezar reza rezo* plegaria* bendi* amen gratitud agradec*
 en: pray prays praying prayer* bless* amen gratitude grateful thankful
 pt: oracao oracoes orar ore rezar reza bencao abenco* amem gratidao agradec*
 fr: priere* prier priez beni* benediction* amen gratitude reconnaissan*
 it: preghier* pregare prega benedi* amen gratitudine grat*
 de: gebet* beten betet segen* gesegnet amen dankbar*
paloma | espiritu ambiente | una paloma que llega volando con su rama | 2.3 | - | -
 es: paz paloma* libertad libre libres espiritu_santo esperanza reconcilia*
 en: peace peaceful dove* freedom free_at_last holy_spirit reconcil*
 pt: paz pomba* liberdade livre livres espirito_santo reconcilia*
 fr: paix colombe* liberte libre libres saint_esprit reconcili*
 it: pace colomb* liberta libero liberi spirito_santo riconcili*
 de: frieden taube* freiheit frei heiliger_geist versohn*
loto | espiritu salud belleza | una flor de loto que se abre sobre el agua | 2.5 | - | -
 es: medita* meditacion yoga mindfulness relaja* calma equilibrio energia_positiva chakra* serenidad interior spa
 en: meditat* yoga mindfulness calm balance_in inner chakra* serenity zen spa
 pt: medita* meditacao yoga ioga mindfulness calma equilibrio chakra* serenidade interior spa
 fr: medit* meditation yoga pleine_conscience calme equilibre chakra* serenite spa
 it: medit* meditazione yoga mindfulness calma equilibrio chakra serenita spa
 de: meditat* meditier* yoga achtsamkeit ruhe gleichgewicht chakra* gelassenheit spa
cielo_luz | espiritu familia | las nubes se abren y bajan los rayos del sol | 2.4 | .1 | -
 es: dios senor_nos cielo cielos fe milagro* alma gloria eterna eterno angel angeles divin* fallec* descanse
 en: god lord heaven* faith miracle* soul glory eternal angel* divine passed_away
 pt: deus senhor_nos ceu ceus fe milagre* alma gloria eterna eterno anjo anjos divin*
 fr: dieu seigneur ciel cieux foi miracle* ame gloire eternel* ange anges divin*
 it: dio signore_ci cielo cieli fede miracol* anima gloria eterna eterno angelo angeli divin*
 de: gott herr_uns himmel glaube* wunder seele ewig* engel gottlich*
guitarra | musica | una guitarra cuyas cuerdas se rasguean | 2.3 | .55 1.1 | -
 es: guitarra* guitarrista* cuerda cuerdas acorde* rock mariachi* acustic*
 en: guitar* chord* strings rock acoustic
 pt: guitarra* violao violoes corda cordas acorde* rock acustic*
 fr: guitare* guitariste* corde cordes accord_de rock acoustique
 it: chitarr* corda corde accordo rock acustic*
 de: gitarre* saite saiten akkord* rock akustisch*
microfono | musica noticias marketing | un micrófono que sube y suelta la voz | 2.2 | .1 | -
 es: microfono* voz cantar canta cantas cantante* canto podcast* entrevista* locutor* conferencia* karaoke hablar_en_publico
 en: microphone* mic voice sing singing singer* podcast* interview* speaker_at karaoke public_speaking
 pt: microfone* voz cantar canta cantor* podcast* entrevista* locutor* karaoke
 fr: micro microphone* voix chanter chante chanteu* podcast* interview* karaoke
 it: microfon* voce cantare canta cantante cantanti podcast* intervist* karaoke
 de: mikrofon* stimme singen singt sanger* podcast* interview* karaoke
audifonos | musica tecnologia | unos audífonos con el ecualizador bailando dentro | 2.3 | .1 | -
 es: audifono* auricular* escuchar escucha escuchas oir playlist spotify audio audiolibro* sonido
 en: headphone* earbud* listen listening playlist spotify audio audiobook* sound
 pt: fone_de_ouvido fones ouvir ouve escutar playlist spotify audio audiolivro* som
 fr: casque_audio ecouteur* ecouter ecoute playlist spotify audio son_de
 it: cuffie auricolar* ascoltare ascolta playlist spotify audio suono
 de: kopfhorer* horen hore zuhoren playlist spotify audio horbuch* klang
piano | musica | un piano cuyas teclas se tocan solas | 2.3 | .4 .8 | -
 es: piano* teclado_musical pianista* melodia* compositor* componer partitura*
 en: piano* pianist* melody melodies composer* compose sheet_music
 pt: piano* pianista* melodia* compositor* compor partitura*
 fr: piano* pianiste* melodie* compositeur* composer partition*
 it: pianoforte pianist* melodia melodie compositore comporre spartit*
 de: klavier* pianist* melodie* komponist* komponier* noten
bocina | musica bodas | una bocina que late con el bajo | 2.2 | .42 .84 | -
 es: bocina* altavoz altavoces parlante* volumen reggaeton salsa_y cumbia* bachata dj sonido_en_vivo antro
 en: speaker* loudspeaker* volume bass dj hip_hop reggaeton nightclub loud
 pt: caixa_de_som alto_falante* volume funk forro samba sertanejo dj balada
 fr: enceinte_audio haut_parleur* volume_sonore basse dj rap techno
 it: cassa_acustica altoparlant* volume_alto dj rap techno discoteca
 de: lautsprecher* lautstarke bass dj techno rap
tambor | musica | un tambor con sus baquetas y su platillo | 2.2 | .19 .38 | -
 es: tambor* bateria_musical baterista* ritmo ritmos percusion compas banda_de
 en: drum drums drummer* rhythm* beat beats percussion marching_band
 pt: tambor* bateria_de baterista* ritmo ritmos percussao batuque
 fr: tambour* batterie_de batteur* rythme* percussion*
 it: tambur* batterista ritmo ritmi percussion*
 de: trommel* schlagzeug* rhythmus takt percussion
vinilo | musica | un disco que sale de su funda y gira | 2.3 | .2 | -
 es: disco discos vinilo* album_de sencillo_de lanzamiento_musical exito_musical tocadiscos clasico clasicos ochentas noventas
 en: vinyl* record_player new_single new_album hit_song eighties nineties classic classics
 pt: disco discos vinil album_de single_de anos_oitenta anos_noventa classico classicos
 fr: disque* vinyle* nouvel_album tube annees_quatre classique*
 it: disco_in vinil* nuovo_album singolo anni_ottanta anni_novanta classico classici
 de: schallplatte* vinyl neues_album hit achtziger neunziger klassiker
nota_musical | musica bodas | las notas suben por su pentagrama | 2.3 | .1 .2 | -
 es: musica musical musicales musico musicos cancion canciones nota_musical serenata orquesta concierto* tema_musical
 en: music musical musician* song songs orchestra concert* tune tunes
 pt: musica musicas musical musico* cancao cancoes orquestra concerto* serenata
 fr: musique* musicien* chanson chansons orchestre* concert* serenade
 it: musica musicale musicist* canzone canzoni orchestra concerto concerti serenata
 de: musik* lied lieder orchester konzert* gesang
periodico | noticias | un periódico que llega girando con su titular | 2.3 | .1 | texto
 es: noticia* periodico* titular titulares prensa periodis* reportaje* portada ultima_hora diario_oficial comunicado
 en: news newspaper* headline* press journalis* breaking reportage front_page
 pt: noticia* jornal jornais manchete* imprensa jornalis* reportagem ultima_hora comunicado
 fr: nouvelles journal journaux presse journalis* reportage* la_une derniere_minute communique
 it: notizi* giornal* stampa giornalis* prima_pagina ultim_ora comunicato
 de: nachricht_des nachrichten zeitung* schlagzeile* presse journalis* eilmeldung titelseite
urna | noticias legal | una urna en la que entra el voto | 2.3 | .1 | -
 es: voto votos votar vota votante* votacion* eleccion elecciones electoral* urna* candidat* democracia referendum
 en: vote votes voting voter* election* electoral ballot* candidate* democracy referendum poll_station
 pt: voto votos votar vota eleitor* votac* eleicao eleicoes eleitoral urna* candidat* democracia
 fr: vote* voter electeur* election* electoral* urne* candidat* democratie referendum
 it: voto voti votare elettor* votazion* elezion* urna urne candidat* democrazia referendum
 de: stimme_abgeben wahlen wahl wahler* abstimmung* wahlurne kandidat* demokratie volksentscheid
atril | noticias legal | alguien que habla en un atril y salen sus palabras | 2.3 | .3 .55 | -
 es: discurso* president* alcalde* alcaldesa gobernador* senador* diputad* politic* ministr* partido_politico campana_electoral anuncio_oficial
 en: speech* president* mayor governor* senator* congressman politic* minister* campaign_trail debate*
 pt: discurso* president* prefeit* governador* senador* deputad* politic* ministr* debate*
 fr: discours president* maire gouverneur* senateur* depute* politique* ministre* debat*
 it: discorso president* sindaco governatore senator* deputat* politic* ministr* dibattito
 de: rede prasident* burgermeister* gouverneur* senator* abgeordnet* politik* minister* debatte*
en_vivo | noticias marketing | un noticiero que se enciende en la pantalla | 2.4 | .1 | -
 es: en_vivo en_directo noticiero* television canal_de transmision* television* programa_de reporter* corresponsal*
 en: live_now on_air newscast television broadcast* tv reporter* correspondent* live_coverage
 pt: ao_vivo telejornal televisao transmissao transmissoes reporter* correspondente*
 fr: en_direct journal_televise television diffusion reporter* correspondant*
 it: in_diretta telegiornale television* trasmission* reporter corrispondent*
 de: live_im tagesschau fernsehen ubertragung* reporter* korrespondent* sendung
bandera | noticias viajes legal | una bandera que se iza y ondea | 2.3 | - | -
 es: bandera* pais paises patria nacion* nacional* independencia ciudadan* pueblo_de orgullos*
 en: flag flags country countries nation* homeland independence citizen* patriot*
 pt: bandeira* pais paises patria nacao nacional* independencia cidada*
 fr: drapeau* pays patrie nation* independance citoyen*
 it: bandiera bandiere paese paesi patria nazion* indipendenza cittadin*
 de: flagge* fahne* land lander heimat nation* unabhangigkeit burger
encuesta | noticias marketing | una encuesta: dos barras y una pasa delante | 2.4 | .62 | num
 es: encuesta* sondeo* porcentaje* estadistica* mayoria minoria la_mitad opinion_publica
 en: poll polls survey* percentage* statistic* majority minority public_opinion
 pt: pesquisa_de enquete* sondagem porcentagem estatistica* maioria minoria opiniao_publica
 fr: sondage* enquete_sur pourcentage* statistique* majorite minorite opinion_publique
 it: sondagg* percentual* statistic* maggioranza minoranza opinione_pubblica
 de: umfrage* prozentsatz statistik* mehrheit minderheit offentliche_meinung
balon | futbol fitness | un balón que bota y gira | 2.3 | .62 1.24 | -
 es: futbol balon balones pelota* mundial liga champions futbolista* jugador* seleccion_nacional soccer
 en: soccer football ball balls world_cup league champions player* national_team
 pt: futebol bola bolas copa_do_mundo liga champions jogador* selecao
 fr: football foot ballon* coupe_du_monde ligue joueu* equipe_nationale
 it: calcio pallone palloni mondiale mondiali serie_a champions calciator* giocator* nazionale
 de: fussball* ball balle weltmeisterschaft bundesliga champions spieler* nationalmannschaft
porteria | futbol | un gol que entra y hincha la red | 2.3 | .1 | -
 es: gol goles golazo* anotar anoto anotaron porteria arco_rival portero* arquero penal penalti goleador*
 en: goal_scored goals_in scored scoring goalkeeper* penalty_kick free_kick striker*
 pt: gol gols golaco marcou goleiro* penalti artilheiro* trave
 fr: but_de marque_un gardien_de_but penalty buteur* cage
 it: gol segnat* segnare portiere rigore cannoniere rete
 de: tor tore torwart* elfmeter torschutze* getroffen
silbato | futbol fitness | un silbato que pita | 2.0 | .1 .8 | -
 es: arbitro* silbat* silbo entrenador* entrenadora coach falta_de reglas inicio_del_partido
 en: referee* whistle* coach coaches coaching foul kickoff rules
 pt: arbitro* apito* apitou treinador* coach regras juiz_do_jogo
 fr: arbitre* sifflet siffle entraineur* coach regles coup_d_envoi
 it: arbitro arbitri fischietto fischio allenator* coach regole
 de: schiedsrichter* pfeife pfiff trainer* coach regeln anpfiff
tarjeta_roja | futbol | una tarjeta roja que se levanta de golpe | 2.0 | .1 | -
 es: tarjeta_roja expuls* sancion* suspendid* castigo penaliza* descalific* fuera_del_juego
 en: red_card sent_off ejected suspended penaliz* disqualif* offside
 pt: cartao_vermelho expuls* suspens* punic* desclassific* impedimento
 fr: carton_rouge expuls* suspendu* sanction* disqualifi* hors_jeu
 it: cartellino_rosso espuls* squalific* sanzion* fuorigioco
 de: rote_karte platzverweis gesperrt strafe disqualifi* abseits
camiseta | futbol belleza | una camiseta que cae en su percha y se estampa el número | 2.2 | .1 | num
 es: camiseta* playera* jersey* uniforme* dorsal remera*
 en: jersey* shirt* tshirt* uniform* kit_number
 pt: camisa* camiseta* uniforme*
 fr: maillot* tee_shirt* uniforme* chemise*
 it: maglia maglietta magliette uniforme divisa camici*
 de: trikot* tshirt* uniform* hemd
marcador | futbol | un marcador que cambia de cifra | 2.2 | .3 | num
 es: marcador* resultado_del_partido empate* empataron gano_el_partido partido partidos remontada* final_del_partido minuto_noventa
 en: score_was scoreboard* match matches game_ended tie tied comeback* final_score
 pt: placar* empate* empatou partida partidas jogo jogos virada
 fr: score match matchs egalite remontada
 it: punteggio partita partite pareggio rimonta
 de: spielstand spiel spiele unentschieden aufholjagd endstand
cancha | futbol educacion | fichas en la cancha y la jugada que se dibuja | 2.4 | .68 | -
 es: cancha* estadio* tactica* estrategia* jugada* alineacion formacion_de defensa ataque plan_de_juego
 en: pitch_side stadium* tactic* strateg* lineup formation game_plan attack_and
 pt: campo_de_futebol estadio* tatic* estrateg* jogada* escalacao
 fr: terrain_de stade* tactique* strateg* composition_de
 it: campo_da stadio stadi tattic* strateg* formazione schema
 de: spielfeld stadion* taktik* strateg* aufstellung spielplan
tractor | agro construccion | un tractor que ara y deja surcos | 2.4 | .1 | -
 es: tractor* maquinaria arar campo_agricola agricultor* agricultura agricola granjer* campesin* terreno_agricola
 en: tractor* farm farms farmer* farming plow* agricultur* field_work
 pt: trator* maquinario arar agricultor* agricultura agricola fazend* lavoura
 fr: tracteur* ferme fermes fermier* agricult* agricole labour*
 it: trattor* fattoria agricolt* agricol* contadin* arare
 de: traktor* bauernhof bauer bauern landwirt* acker pflug*
maiz | agro comida | una mazorca que se abre | 2.2 | .1 | -
 es: maiz elote* mazorca* milpa tortilla* grano granos cultivo* cultivar
 en: corn maize cob grain grains crop crops cultivat*
 pt: milho espiga* grao graos cultivo* cultivar
 fr: mais_doux epi epis grain* culture_de cultiver
 it: mais pannocchi* cereal* coltiv*
 de: mais maiskolben getreide korn anbau* anbauen
vaca | agro comida | una vaca que mastica y mueve las orejas | 2.2 | - | -
 es: vaca vacas ganado ganader* leche lacteo* queso* ordena* rancho* becerro*
 en: cow cows cattle milk dairy cheese ranch* livestock calf
 pt: vaca vacas gado pecuaria leite laticinio* queijo* rancho* bezerro*
 fr: vache* betail lait laitier* fromage* elevage veau
 it: mucca mucche bestiame latte latticin* formaggi* allevament* vitello
 de: kuh kuhe vieh milch kase* viehzucht kalb
gallina | agro comida | una gallina que picotea y pone un huevo | 2.2 | .32 | -
 es: gallina* pollo pollos huevo huevos gallinero* ave aves corral pollito*
 en: hen hens chicken* egg eggs poultry coop
 pt: galinha* frango* ovo ovos galinheiro ave aves pintinho*
 fr: poule* poulet* oeuf oeufs volaille* poulailler
 it: gallin* pollo polli uovo uova pollame pollaio
 de: henne* huhn huhner hahnchen ei eier geflugel
trigo | agro comida | espigas que crecen y se mecen | 2.3 | - | -
 es: trigo espiga* siembra sembrar sembro semilla* harina cereal* cosecha_de temporada_de_siembra
 en: wheat sow sowing seed seeds flour cereal* harvest_season
 pt: trigo espigas semear semente* plantio farinha cereal cereais safra
 fr: ble epis_de semer semence* graines farine cereale*
 it: grano frumento spighe seminare semi farina cereali
 de: weizen saen saat samen mehl getreideernte
riego | agro ambiente | un aspersor que riega y brotan las plantas | 2.3 | - | -
 es: riego* regar riega aspersor* sistema_de_riego invernadero* huerto* jardin jardines fertiliz*
 en: irrigat* sprinkler* watering greenhouse_farm orchard garden gardens fertiliz*
 pt: irrig* regar aspersor* estufa_de horta* jardim jardins fertiliz* adubo*
 fr: irrig* arros* serre potager* jardin jardins engrais
 it: irrig* innaffi* serra_agricola orto giardin* fertilizz* concim*
 de: bewasser* giessen gewachshaus garten beet dunger
cosecha | agro comida salud | una canasta que se llena de verduras | 2.4 | .1 .2 | -
 es: cosecha* cosechar verdura* vegetal* hortaliza* organic* del_campo mercado_local canasta* fruta frutas ensalada*
 en: harvest* vegetable* veggies organic produce farmers_market basket fruit fruits salad*
 pt: colheita* colher_os verdura* legume* hortalica* organic* feira cesta fruta frutas salada*
 fr: recolte* legume* bio marche_local panier fruit fruits salade*
 it: raccolt* verdur* ortaggi biologic* mercato_contadino cesto frutta insalat*
 de: ernte* gemuse bio wochenmarkt korb obst salat*
'''

# una palabra que casi siempre quiere decir otra cosa si tiene esto cerca (± 5 palabras): no saca su objeto
SI_CERCA = {
    'senor_nos': '-', 'cat': 'food_truck', 'os': 'custar olhos de', 'land': 'auf_dem', 'free_at_last': '-', 'match': 'perfect', 'partido': 'politico', 'ball': 'game_on', 'mais': '-', 'spiel': '-', 'tor': '-', 'tie': 'suit neck', 'ei': '-', 'rete': 'social internet', 'os_': '-', 'pays': '-', 'ave': 'maria fenix', 'colher_os': '-', 'libre': 'aire tiempo mercado', 'livre': 'ar tempo mercado', 'voz': 'mensaje_de nota_de', 'cielo': 'raso abierto', 'disco': 'duro', 'discos': 'duros', 'record': '-', 'fe': 'de_erratas', 'alma': '-',
    'banco': 'sentar* sienta* sento parque plaza madera iglesia peces arena imagenes sangre datos cocina', 'bancos': 'sentar* parque plaza peces', 'bank': 'river* blood food', 'banca': 'sentar* parque giardin*',
    'copa': 'mundo mundial america futbol final arbol sombrero', 'copas': 'mundo arbol*', 'cup': 'world', 'planta': 'baja primera segunda alta tercera piso produccion', 'plantas': 'pisos', 'carta': 'amor',
    'plato': 'fuerte_de roto', 'raices': 'cuadrada* bienes', 'red': 'carpet flag color pesca', 'mar': 'dudas', 'clase': 'media primera segunda social', 'clases': 'sociales', 'historia_de': 'terror',
    'titulo': 'video cancion pelicula', 'carrera': 'correr maraton* kilometros autos caballos policial', 'carreras': 'autos caballos', 'pan': 'am', 'drop': 'price*', 'book': 'now appointment table flight call', 'right': 'now here away side turn',
    'mesa': 'redonda directiva trabajo', 'table': 'content*', 'cara_la': '-', 'cl*': '-', 'or': '-', 'essen': '-', 'cuarto': 'lugar grado paso punto', 'cuartos': 'final', 'quarto': 'lugar', 'quarta': 'feira', 'interes': 'mostrar tener_en perder_el', 'interest': 'show* lose',
    'capital': 'ciudad pais humano provincia mayuscula', 'oro': 'medalla*', 'gold': 'medal*', 'see': '-', 'balance': 'cuenta', 'derecho': 'sigue lado todo recto', 'right now': '-', 'mundo': 'todo_el', 'world': 'cup', 'social': 'media', 'casa': 'blanca discografica', 'house': 'white music',
    'caja': 'torax', 'pago': 'por_ver', 'lana': 'sueter oveja tejer', 'plata': 'medalla rio', 'note': '-', 'corriente': '-', 'gericht': 'schmeckt lecker', 'meta': 'facebook instagram', 'but': '-', 'personas': '-', 'cours': 'eau', 'tour': 'france guide', 'test': 'embarazo covid sangre', 'camere': '-', 'lecture': '-', 'camera': '-', 'fall': '-', 'rad': '-', 'ring': 'bell phone alarm', 'vol': 'sac', 'bau': '-', 'bonus': '-', 'nail': 'it', 'feu': '-', 'cas': '-', 'pare': 'de', 'mass': '-', 'masse': '-', 'time': 'first last next every same long', 'tiempo': 'mucho hace al_mismo', 'win': 'win', 'free': 'feel time', 'note_de': '-', 'cor': '-', 'serie': '-', 'lift': '-', 'block': '-', 'ola': '-', 'visto': 'has he como', 'sole': '-', 'sol': 'peruan*', 'legal': '-', 'mode': '-', 'party': 'third political', 'record': '-', 'cold_season': '-', 'nota_dez': '-',
}
# frases hechas: el objeto que nombran no está ahí
HECHAS = '''por favor dios|dios mio|oh my god|mon dieu|mein gott|mio dio|meu deus|raining cats and dogs|dar gato por liebre|hay gato encerrado|buscarle tres pies al gato|en alta voz|al pie de la vaca|tirar la pelota|the ball is in your court|a la mitad del partido|echar la casa por la ventana|a pie de casa|vale la pena|valer la pena|pan comido|piece of cake|costar un ojo de la cara|cuesta un ojo de la cara|tomar el pelo|meter la pata|romper el hielo|a la carta|punto de vista|
en el plato fuerte|dar en el clavo|poner las cartas sobre la mesa|sobre la mesa|cuello de botella|de la noche a la manana|banco de imagenes|base de datos|tirar la toalla|lluvia de ideas|irse por las ramas|por las ramas|
el corazon del asunto|a puerta cerrada|a las puertas de|cerrar la puerta a|cost an arm and a leg|spill the beans|hit the road|out of the box|think outside the box|on the table|under the table|at the end of the day|
break the bank|bank on|by the book|a ouvert ferme|coup de foudre|in bocca al lupo|costare un occhio della testa|unter dem strich|dar uma mao|pagar o pato|chutar o balde|custar os olhos da cara|en cuenta|de cuenta|me doy cuenta|te das cuenta|se da cuenta|
darse cuenta|tener en cuenta|a cuenta de|en agua de borrajas|aguas pasadas|como pez en el agua|mar de dudas|en el fondo del mar|no hay de que|hacerse agua la boca|poner en juego|a medio plazo|de cara a|dar cara|por si las moscas|de libro|como un libro abierto'''.replace('\n', '')

# lo que niega (no saca el objeto, salvo los «anti») y lo que devuelve el sentido
NIEGA = set('no ni sin nunca jamas tampoco nada not never without dont doesnt didnt isnt arent wont cant nao sem nem nunca jamais pas sans rien aucun non senza mai nessun nicht kein keine keinen ohne nie niemals'.split())
PERO = set('pero sino solo aunque but only mas porem senao mais seulement ma solo aber sondern nur'.split())
# contra lo malo: con esto delante, la deuda se rompe, la fábrica se limpia…
QUITA = set('elimina eliminar quita quitar evita evitar reduce reducir combate combatir contra liquida liquidar paga pagar salir sal libera liberar liberate acaba acabar limpia limpiar adios stop fight against reduce remove get_rid pay payoff escape goodbye end '
            'eliminar evitar reduzir combater contra pagar sair eliminer eviter reduire lutter contre payer sortir eliminare evitare ridurre combattere contro uscire vermeide reduzieren gegen befreien tilgen'.split())
# el video de qué va (director, planificador, mirada) → los temas de aquí
TEMAS_DE = {'inmobiliaria': ('inmobiliaria', 'construccion'), 'comida': ('comida',), 'restaurante': ('comida',), 'cocina': ('comida',), 'negocios': ('negocios', 'finanzas', 'marketing'), 'finanzas': ('finanzas', 'negocios'), 'marketing': ('marketing', 'negocios', 'tecnologia'),
            'tecnologia': ('tecnologia', 'marketing'), 'salud': ('salud', 'fitness'), 'belleza': ('belleza', 'salud'), 'moda': ('belleza', 'negocios'), 'fitness': ('fitness', 'salud'), 'deporte': ('futbol', 'fitness'), 'boda': ('bodas', 'familia'), 'fiesta': ('bodas',), 'xv': ('bodas',),
            'musica': ('musica', 'bodas'), 'foto': ('viajes', 'bodas'), 'viajes': ('viajes',), 'educacion': ('educacion', 'ambiente'), 'familia': ('familia', 'bodas'), 'motivacion': ('fitness', 'negocios', 'educacion'), 'humor': (), 'legal': ('legal', 'finanzas'), 'coches': ('coches',),
            'construccion': ('construccion', 'inmobiliaria'), 'ambiente': ('ambiente', 'educacion'), 'mascotas': ('mascotas', 'familia'), 'religion': ('espiritu', 'familia'), 'espiritual': ('espiritu', 'salud'), 'noticias': ('noticias', 'legal'), 'politica': ('noticias', 'legal'), 'futbol': ('futbol', 'fitness'), 'agro': ('agro', 'ambiente', 'comida'), 'campo': ('agro', 'ambiente'), 'general': ()}
NOMBRES = {'mascotas': 'mascotas y animales', 'espiritu': 'religión y espiritualidad', 'musica': 'música', 'noticias': 'política y noticias', 'futbol': 'fútbol', 'agro': 'campo y agricultura', 'inmobiliaria': 'casas y propiedades', 'comida': 'comida y restaurantes', 'negocios': 'negocios y ventas', 'finanzas': 'dinero y finanzas', 'marketing': 'marketing y redes', 'tecnologia': 'tecnología e IA', 'salud': 'salud y medicina', 'belleza': 'belleza',
           'fitness': 'fitness y deporte', 'bodas': 'bodas y eventos', 'viajes': 'viajes', 'coches': 'coches', 'educacion': 'educación y conocimiento', 'legal': 'leyes y seguros', 'familia': 'familia y emociones', 'construccion': 'construcción y hogar', 'ambiente': 'medio ambiente'}


def _leer():
    out, act = {}, None
    for l in FICHAS.strip().split('\n'):
        if not l.startswith(' '):
            nombre, temas, que, dur, ecos, marcas = (x.strip() for x in l.split('|'))
            act = out[nombre] = {'temas': tuple(temas.split()), 'que': que, 'dur': float(dur), 'ecos': tuple(float(x) for x in ecos.split() if x != '-'), 'marcas': frozenset(m for m in marcas.split() if m != '-'), 'dice': {}}
        else:
            trozos = l.replace('  ', ' ').split(': ')
            lang = trozos[0].strip()
            act['dice'][lang] = tuple(trozos[1].split())
    return out


OBJETOS = _leer()
