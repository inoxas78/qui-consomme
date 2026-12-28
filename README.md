# Qui Consomme

**Who is using the electricity right now?** A Home Assistant integration that splits your house consumption between uses, from one power sensor and whatever clues you already have. When it doubts, it asks you on your phone, and it learns from the answer.

[Version française](#français)

![The two cards, with made-up data](images/cards-en.png)

## What you get

- **Energy and cost per use**: heating and cooling, hot water, cooking, laundry, fridges, TV and office, lighting, car, always on, other.
- **Questions by notification**: "About 2,100 W since 18:24. My guess: hob." One press answers. Only on the phones you choose, only when you are home, with a daily limit.
- **An algorithm that feeds itself**: your answers, plus the draws that a measurement already proves, train a small model that runs entirely in Home Assistant. The more you answer, the less it asks.
- **Two cards**, added to the card picker automatically: the split (donut, hour by hour, live) and every big draw with its answer.
- **Every appliance on a click**: open a use to see its appliances, their kWh over the period and their power right now, marked as measured, estimated or answered by you.
- **Slow sensors are understood**: thermostats read through a cloud (Neviweb, Hilo...) speak minutes after the meter. Their heaters are recognised and no longer taken for cooking.
- **Late answers count**: an answer given the next day moves the energy to the right use, at the right hour.

Nothing leaves your home: no cloud, no account, no Python dependency.

## Install

1. In HACS, open the menu, then **Custom repositories**. Add `https://github.com/inoxas78/qui-consomme` with the type **Integration**.
2. Download **Qui Consomme**, then restart Home Assistant.
3. **Settings → Devices & services → Add integration → Qui Consomme**.
4. On a dashboard, add the cards **Qui Consomme** and **Qui Consomme: draws**.

**To update**: in HACS, open **Qui Consomme** and press **Update** (menu → **Update information** if it does not show yet), restart Home Assistant, then reload the page or close and reopen the app. Your settings, answers and history are kept.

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
| Price and grid import meter | Real costs, solar and dynamic tariffs included |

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
| `qui_consomme.review` | Read the past draws again and correct those caused by a late sensor (runs by itself once after the update to 0.3.1) |

---

## Français

**Qui consomme en ce moment ?** Cette intégration Home Assistant répartit la consommation de la maison par usage, à partir d'un seul capteur de puissance et des indices que vous avez déjà. Quand elle hésite, elle vous demande sur votre téléphone, et elle apprend de la réponse.

- **Énergie et coût par usage** : chauffage et clim, eau chaude, cuisson, lavage, froid, TV et bureau, éclairage, voiture, veilles, autres.
- **Questions par notification**, seulement sur les téléphones choisis, seulement quand vous êtes là, avec un maximum par jour.
- **Un algorithme qui s'alimente tout seul** : vos réponses et les appels déjà prouvés par une mesure entraînent un petit modèle, qui tourne entièrement chez vous. Plus vous répondez, moins il demande.
- **Deux cartes** ajoutées d'office au sélecteur de cartes.
- **Les capteurs lents sont compris** : les thermostats lus par internet (Neviweb, Hilo...) parlent plusieurs minutes après le compteur. Leurs radiateurs sont reconnus et ne passent plus pour de la cuisson.
- **Chaque appareil au clic** : ouvrez un usage pour voir ses appareils, leurs kWh sur la période et leurs watts en ce moment, avec l'origine du chiffre (mesuré, estimé ou votre réponse).
- **Répondre après coup** corrige les totaux, à la bonne heure.

### Installation

1. Dans HACS, ouvrez le menu puis **Dépôts personnalisés**. Ajoutez `https://github.com/inoxas78/qui-consomme` avec le type **Intégration**.
2. Téléchargez **Qui Consomme**, puis redémarrez Home Assistant.
3. **Paramètres → Appareils et services → Ajouter une intégration → Qui Consomme**.
4. Sur un tableau de bord, ajoutez les cartes **Qui Consomme** et **Qui Consomme : appels**.

**Mettre à jour** : dans HACS, ouvrez **Qui Consomme** et appuyez sur **Mettre à jour** (menu → **Mettre à jour les informations** si rien n'apparaît), redémarrez Home Assistant, puis rechargez la page ou fermez et rouvrez l'application. Vos réglages, vos réponses et votre historique sont conservés.

L'installation est un questionnaire en six écrans, déjà rempli d'après le nom de vos capteurs : compteur, appareils mesurés, indices, coûts, questions, puis vérification. Il refuse un capteur utilisé deux fois ou sans valeur, liste les prises qu'il n'a pas su ranger et dit ce qui manque. Tout se change ensuite avec **Configurer**.

<table><tr valign="top">
<td><b>1. Le compteur</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-1.png" width="260" alt="Le compteur"><br><br><b>3. Les indices</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-3.png" width="260" alt="Les indices"></td>
<td><b>2. Ce qui est déjà mesuré</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-2.png" width="260" alt="Ce qui est déjà mesuré"></td>
<td><b>4. Les coûts</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-4.png" width="260" alt="Les coûts"><br><br><b>5. Les questions</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-5.png" width="260" alt="Les questions"><br><br><b>6. Vérification</b><br><img src="https://raw.githubusercontent.com/inoxas78/qui-consomme/main/images/setup-fr-6.png" width="260" alt="Vérification"></td>
</tr></table>

<sub>Captures d'une maison de test, avec des capteurs inventés.</sub>

Seule la puissance totale de la maison est obligatoire (solaire et batterie compris), idéalement mise à jour toutes les 1 à 5 secondes. Les autres capteurs rendent les devinettes plus sûres : prises connectées, présence en cuisine, clims, débit d'eau froide, température du four, prix et compteur d'import.

### Limites

- C'est une estimation : deux appareils de même puissance se ressemblent.
- Sous 900 W environ, les appareils ne sont pas étudiés un par un.
- L'empreinte d'eau du lave-vaisselle vient d'une seule machine ; la vôtre peut se remplir autrement.
- Les premiers jours sont les moins précis.

## License

MIT
