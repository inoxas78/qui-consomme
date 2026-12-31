# Qui Consomme

**Who is using the electricity right now?** A Home Assistant integration that splits your house consumption between uses, from one power sensor and whatever clues you already have. When it doubts, it asks you on your phone, and it learns from the answer.

[Version française](#français)

![The two cards, with made-up data](images/cards-en.png)

## What you get

- **Energy and cost per use**: heating and cooling, hot water, cooking, laundry, fridges, TV and office, lighting, car, always on, other.
- **Questions by notification**: "About 2,100 W since 18:24. My guess: hob." One press answers. Only on the phones you choose, only when you are home, with a daily limit.
- **An algorithm that feeds itself**: your answers, plus the draws that a measurement already proves, train a small model that runs entirely in Home Assistant. The more you answer, the less it asks.
- **Right now**: the draws card shows the big draw going on. Name it yourself, without waiting for a question.
- **Three cards**, added to the card picker automatically: the split (donut, hour by hour, live), every big draw with its answer, and the [network map](#the-network-map).
- **Every appliance on a click**: open a use to see its appliances, their kWh over the period and their power right now, marked as measured, estimated or answered by you.
- **Slow sensors are understood**: thermostats read through a cloud (Neviweb, Hilo...) speak minutes after the meter. Their heaters are recognised and no longer taken for cooking.
- **New appliances are offered**: a new plug, sub-meter or Powercalc lamp is proposed on your phone and on the cards. See [new appliances](#new-appliances).
- **Late answers count**: an answer given the next day moves the energy to the right use, at the right hour.

Nothing leaves your home: no cloud, no account, no Python dependency.

## Install

1. In HACS, search for **Qui Consomme**. Not found yet? Open the menu, then **Custom repositories**, and add `https://github.com/inoxas78/qui-consomme` with the type **Integration**.
2. Download **Qui Consomme**, then restart Home Assistant.
3. **Settings → Devices & services → Add integration → Qui Consomme**.
4. On a dashboard, add the cards **Qui Consomme** and **Qui Consomme: draws**. For the map, see [the network map](#the-network-map).

**To update**: in HACS, open **Qui Consomme** and press **Update** (menu → **Update information** if it does not show yet), restart Home Assistant, then reload the page or close and reopen the app. Your settings, answers and history are kept.

**"Custom element doesn't exist"?** The page was opened while Home Assistant was still starting. Wait for the end of the start, then reload the page, or close and reopen the app. Since 0.5.7 the cards are also copied to `www/qui_consomme` and listed in the dashboard resources, so this no longer happens (except with resources written in YAML). Both are removed when you delete the integration.

The setup is a six-screen questionnaire, already filled in from the names of your sensors: meter, measured appliances, clues, costs, questions, then a check. It refuses a sensor used twice or without a value, lists the plugs it could not sort, and tells you what is missing. Change anything later with **Configure**.

<table><tr valign="top">
<td><b>1. The meter</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-1.png" width="260" alt="The meter"><br><br><b>3. The clues</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-3.png" width="260" alt="The clues"></td>
<td><b>2. What is already measured</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-2.png" width="260" alt="What is already measured"></td>
<td><b>4. The costs</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-4.png" width="260" alt="The costs"><br><br><b>5. The questions</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-5.png" width="260" alt="The questions"><br><br><b>6. Check</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-en-6.png" width="260" alt="Check"></td>
</tr></table>

<sub>Screens from a test home with made-up sensors.</sub>

The only required sensor is the total power of the house, solar and battery included. It works best when updated every 1 to 5 seconds (a clamp meter such as a Shelly EM).

| Optional clue | What it brings |
|---|---|
| Smart plugs and sub-meters | Measured uses, removed from the riddle |
| Kitchen motion sensor | Tells cooking from everything else |
| Air conditioners, and their energy meters | Avoids mistaking them for an appliance |
| Cold water flow | Recognises the dishwasher by the way it fills up |
| Oven temperature | Proves the oven is on |
| Price and grid import meter | Real costs, solar and dynamic tariffs included. The import meter must be a live one: leave it empty for data from a supplier's web site |

## The network map

A map like the one of Zigbee2MQTT, of everything the analysis reads: your sensors, the gateway they go through, and what is wrong with them.

<img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/network-en.png" width="820" alt="The network map, with a made-up home">

**Add it in its own tab, full screen**

1. Open your dashboard, press the pencil (**Edit**), then **+** next to the tabs.
2. Give the tab a title and an icon (`mdi:graph-outline`), and choose the view type **Panel (single card)**. Save.
3. In this tab, press **Add card**, search for **Qui Consomme: network**, and save.

In YAML, the same tab is:

```yaml
- title: Network
  path: network
  icon: mdi:graph-outline
  type: panel
  cards:
    - type: custom:qui-consomme-network-card
```

**Read it**: the color is the use, a thick line means many watts, a dot runs each time a reading comes in. A **red dashed circle** does not answer. An **orange clock** marks a sensor that speaks minutes after the meter. Press a circle for its details, drag it, zoom with the wheel or two fingers.

A sensor is missing from the map? Add it with **Configure**: the map draws exactly what you chose there. The card is not in the list? Reload the page, or close and reopen the app.

## New appliances

When something that measures power is set up **after** Qui Consomme (a plug, a sub-meter, a lamp discovered by Powercalc...), it is offered to you a few minutes later: one notification for all, and a **New appliances** box at the top of the cards. Choose the use and press **Add**: nothing restarts.

In **Configure → The questions**, choose what happens:

| Option | Effect |
|---|---|
| **Ask me** (default) | Nothing is added without you |
| **Add it by itself** | What is recognised without doubt is added, with an **Undo** button; the rest is asked |
| **Do nothing** | No detection |

Only administrators can add or ignore an appliance from the cards. What was already there is never brought up. To see it anyway, run the action `qui_consomme.find_sensors`. Left out, to avoid counting twice: sums and groups, solar panels, batteries, and an estimate of an appliance that a plug already measures. One case cannot be seen: a lamp estimated by Powercalc and plugged into a followed plug. Ignore that lamp.

## How it decides

1. What is measured is counted first, then the floor that never stops.
2. Each big draw is described: power, length, sharp or smooth start, on/off pace, hour, presence in the kitchen.
3. Hand-written rules look for a proof (hot oven, water signature, running air conditioner...).
4. Without a proof, the draw is compared with your past answers. The rules vote too, but a rule you often contradict loses its weight, and features that tell your appliances apart gain some.
5. If the result is still doubtful, you get a question, unless you have already said "I don't know" to similar ones.

The **Share of right guesses** sensor is judged *before* each answer is learnt, over the last 30 answers. It is not a flattering number computed on known data.

## Limits

- This is an estimate. Two appliances that draw the same power at the same time look alike.
- Appliances under about 900 W are not studied one by one: they land in "Fridges & dehumidifiers" or "Other".
- The dishwasher signature comes from one machine. Yours may fill up differently; your answers will teach it anyway.
- The first days are the least accurate: the always-on floor needs about six quiet hours to settle.
- iOS shows about ten choices in a notification, Android three. The full list is in the **What is running?** entity.

## Actions

| Action | Use |
|---|---|
| `qui_consomme.answer` | Answer for a draw: `id`, `appliance` |
| `qui_consomme.clear_answer` | Forget an answer given by mistake |
| `qui_consomme.test_question` | Send a test question; the answer is not learnt |
| `qui_consomme.add_sensor`, `ignore_sensor` | Follow or ignore a new appliance |
| `qui_consomme.find_sensors` | Offer every power sensor not followed yet, even an old one |
| `qui_consomme.fill_costs` | Price, with your fixed price, the past hours left without a cost (31 days at most, not for solar homes) |
| `qui_consomme.review` | Read the past draws again and correct those caused by a late sensor (runs by itself once after the update to 0.4.0) |

---

## Français

**Qui consomme en ce moment ?** Cette intégration Home Assistant répartit la consommation de la maison par usage, à partir d'un seul capteur de puissance et des indices que vous avez déjà. Quand elle hésite, elle vous demande sur votre téléphone, et elle apprend de la réponse.

- **Énergie et coût par usage** : chauffage et clim, eau chaude, cuisson, lavage, froid, TV et bureau, éclairage, voiture, veilles, autres.
- **Questions par notification**, seulement sur les téléphones choisis, seulement quand vous êtes là, avec un maximum par jour.
- **En ce moment** : la carte des appels montre le gros appel en cours. Dites vous-même ce qui tourne, sans attendre la question.
- **Un algorithme qui s'alimente tout seul** : vos réponses et les appels déjà prouvés par une mesure entraînent un petit modèle, qui tourne entièrement chez vous. Plus vous répondez, moins il demande.
- **Trois cartes** ajoutées d'office au sélecteur de cartes : la répartition, les appels un par un et la [carte du réseau](#la-carte-du-réseau).
- **Les capteurs lents sont compris** : les thermostats lus par internet (Neviweb, Hilo...) parlent plusieurs minutes après le compteur. Leurs radiateurs sont reconnus et ne passent plus pour de la cuisson.
- **Les nouveaux appareils sont proposés** : une nouvelle prise, un sous-compteur ou une lampe Powercalc est proposé sur le téléphone et sur les cartes. Voir [les nouveaux appareils](#les-nouveaux-appareils).
- **Chaque appareil au clic** : ouvrez un usage pour voir ses appareils, leurs kWh sur la période et leurs watts en ce moment, avec l'origine du chiffre (mesuré, estimé ou votre réponse).
- **Répondre après coup** corrige les totaux, à la bonne heure.

### Installation

1. Dans HACS, cherchez **Qui Consomme**. Pas encore trouvé ? Ouvrez le menu puis **Dépôts personnalisés**, et ajoutez `https://github.com/inoxas78/qui-consomme` avec le type **Intégration**.
2. Téléchargez **Qui Consomme**, puis redémarrez Home Assistant.
3. **Paramètres → Appareils et services → Ajouter une intégration → Qui Consomme**.
4. Sur un tableau de bord, ajoutez les cartes **Qui Consomme** et **Qui Consomme : appels**.

**Mettre à jour** : dans HACS, ouvrez **Qui Consomme** et appuyez sur **Mettre à jour** (menu → **Mettre à jour les informations** si rien n'apparaît), redémarrez Home Assistant, puis rechargez la page ou fermez et rouvrez l'application. Vos réglages, vos réponses et votre historique sont conservés.

**« Custom element doesn't exist » ?** La page a été ouverte pendant que Home Assistant démarrait. Attendez la fin du démarrage, puis rechargez la page, ou fermez et rouvrez l'application. Depuis la 0.5.7, les cartes sont aussi copiées dans `www/qui_consomme` et ajoutées aux ressources des tableaux de bord : cela n'arrive plus (sauf si vos ressources sont écrites en YAML). Les deux sont retirés quand vous supprimez l'intégration.

L'installation est un questionnaire en six écrans, déjà rempli d'après le nom de vos capteurs : compteur, appareils mesurés, indices, coûts, questions, puis vérification. Il refuse un capteur utilisé deux fois ou sans valeur, liste les prises qu'il n'a pas su ranger et dit ce qui manque. Tout se change ensuite avec **Configurer**.

<table><tr valign="top">
<td><b>1. Le compteur</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-1.png" width="260" alt="Le compteur"><br><br><b>3. Les indices</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-3.png" width="260" alt="Les indices"></td>
<td><b>2. Ce qui est déjà mesuré</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-2.png" width="260" alt="Ce qui est déjà mesuré"></td>
<td><b>4. Les coûts</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-4.png" width="260" alt="Les coûts"><br><br><b>5. Les questions</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-5.png" width="260" alt="Les questions"><br><br><b>6. Vérification</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-6.png" width="260" alt="Vérification"></td>
</tr></table>

<sub>Captures d'une maison de test, avec des capteurs inventés.</sub>

Seule la puissance totale de la maison est obligatoire (solaire et batterie compris), idéalement mise à jour toutes les 1 à 5 secondes. Les autres capteurs rendent les devinettes plus sûres : prises connectées, présence en cuisine, clims, débit d'eau froide, température du four, prix et compteur d'import.

### La carte du réseau

Une carte comme celle de Zigbee2MQTT, avec tout ce que le calcul lit : vos capteurs, la passerelle par laquelle ils passent et ce qui ne va pas.

<img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/network-fr.png" width="820" alt="La carte du réseau, avec une maison inventée">

**L'ajouter dans son propre onglet, en plein écran**

1. Ouvrez votre tableau de bord, appuyez sur le crayon (**Modifier**), puis sur **+** à côté des onglets.
2. Donnez un titre et une icône à l'onglet (`mdi:graph-outline`), et choisissez le type de vue **Panneau (une seule carte)**. Enregistrez.
3. Dans cet onglet, appuyez sur **Ajouter une carte**, cherchez **Qui Consomme : réseau** et enregistrez.

En YAML, le même onglet s'écrit :

```yaml
- title: Réseau
  path: reseau
  icon: mdi:graph-outline
  type: panel
  cards:
    - type: custom:qui-consomme-network-card
```

**La lire** : la couleur indique l'usage, un trait épais beaucoup de watts, et un point file à chaque mesure reçue. Un **rond rouge en pointillés** ne répond pas. Une **horloge orange** signale un capteur qui parle plusieurs minutes après le compteur. Appuyez sur un rond pour sa fiche, déplacez-le, zoomez à la molette ou à deux doigts.

Il manque un capteur ? Ajoutez-le avec **Configurer** : la carte dessine exactement ce que vous y avez choisi. La carte n'est pas dans la liste ? Rechargez la page, ou fermez et rouvrez l'application.

### Les nouveaux appareils

Quand un appareil qui mesure une puissance est installé **après** Qui Consomme (une prise, un sous-compteur, une lampe découverte par Powercalc...), il vous est proposé quelques minutes plus tard : une seule notification pour tous, et un encadré **Nouveaux appareils** en haut des cartes. Choisissez l'usage, appuyez sur **Ajouter** : rien ne redémarre.

Dans **Configurer → Les questions**, choisissez ce qui se passe :

| Option | Effet |
|---|---|
| **Me demander** (par défaut) | Rien n'est ajouté sans vous |
| **L'ajouter tout seul** | Ce qui est reconnu sans doute est ajouté, avec un bouton **Annuler** ; le reste est demandé |
| **Ne rien faire** | Pas de détection |

Seuls les administrateurs peuvent ajouter ou ignorer un appareil depuis les cartes. Ce qui existait déjà n'est jamais proposé. Pour le voir quand même, lancez l'action `qui_consomme.find_sensors`. Sont écartés, pour ne rien compter deux fois : les totaux et groupes, les panneaux solaires, les batteries, et l'estimation d'un appareil déjà mesuré par une prise. Un cas reste invisible : une lampe estimée par Powercalc et branchée sur une prise suivie. Ignorez cette lampe.

### Limites

- C'est une estimation : deux appareils de même puissance se ressemblent.
- Sous 900 W environ, les appareils ne sont pas étudiés un par un.
- L'empreinte d'eau du lave-vaisselle vient d'une seule machine ; la vôtre peut se remplir autrement.
- Les premiers jours sont les moins précis.

## License

MIT
