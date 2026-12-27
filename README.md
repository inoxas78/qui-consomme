# Qui Consomme

**Who is using the electricity right now?** A Home Assistant integration that splits your house consumption between uses, from one power sensor and whatever clues you already have. When it doubts, it asks you on your phone, and it learns from the answer.

[Version française](#français)

![The two cards, with made-up data](images/cards-en.png)

## What you get

- **Energy and cost per use**: heating and cooling, hot water, cooking, laundry, fridges, TV and office, lighting, car, always on, other.
- **Questions by notification**: "About 2,100 W since 18:24. My guess: hob." One press answers. Only on the phones you choose, only when you are home, with a daily limit.
- **An algorithm that feeds itself**: your answers, plus the draws that a measurement already proves, train a small model that runs entirely in Home Assistant. The more you answer, the less it asks.
- **Two cards**, added to the card picker automatically: the split (donut, hour by hour, live) and every big draw with its answer.
- **Late answers count**: an answer given the next day moves the energy to the right use, at the right hour.

Nothing leaves your home: no cloud, no account, no Python dependency.

## Install

1. In HACS, open the menu, then **Custom repositories**. Add `https://github.com/inoxas78/qui-consomme` with the type **Integration**.
2. Download **Qui Consomme**, then restart Home Assistant.
3. **Settings → Devices & services → Add integration → Qui Consomme**.
4. On a dashboard, add the cards **Qui Consomme** and **Qui Consomme: draws**.

The setup is a six-screen questionnaire, already filled in from the names of your sensors: meter, measured appliances, clues, costs, questions, then a check. It refuses a sensor used twice or without a value, lists the plugs it could not sort, and tells you what is missing. Change anything later with **Configure**.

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

---

## Français

**Qui consomme en ce moment ?** Cette intégration Home Assistant répartit la consommation de la maison par usage, à partir d'un seul capteur de puissance et des indices que vous avez déjà. Quand elle hésite, elle vous demande sur votre téléphone, et elle apprend de la réponse.

- **Énergie et coût par usage** : chauffage et clim, eau chaude, cuisson, lavage, froid, TV et bureau, éclairage, voiture, veilles, autres.
- **Questions par notification**, seulement sur les téléphones choisis, seulement quand vous êtes là, avec un maximum par jour.
- **Un algorithme qui s'alimente tout seul** : vos réponses et les appels déjà prouvés par une mesure entraînent un petit modèle, qui tourne entièrement chez vous. Plus vous répondez, moins il demande.
- **Deux cartes** ajoutées d'office au sélecteur de cartes.
- **Répondre après coup** corrige les totaux, à la bonne heure.

### Installation

1. Dans HACS, ouvrez le menu puis **Dépôts personnalisés**. Ajoutez `https://github.com/inoxas78/qui-consomme` avec le type **Intégration**.
2. Téléchargez **Qui Consomme**, puis redémarrez Home Assistant.
3. **Paramètres → Appareils et services → Ajouter une intégration → Qui Consomme**.
4. Sur un tableau de bord, ajoutez les cartes **Qui Consomme** et **Qui Consomme: draws**.

L'installation est un questionnaire en six écrans, déjà rempli d'après le nom de vos capteurs : compteur, appareils mesurés, indices, coûts, questions, puis vérification. Il refuse un capteur utilisé deux fois ou sans valeur, liste les prises qu'il n'a pas su ranger et dit ce qui manque. Tout se change ensuite avec **Configurer**.

Seule la puissance totale de la maison est obligatoire (solaire et batterie compris), idéalement mise à jour toutes les 1 à 5 secondes. Les autres capteurs rendent les devinettes plus sûres : prises connectées, présence en cuisine, clims, débit d'eau froide, température du four, prix et compteur d'import.

### Limites

- C'est une estimation : deux appareils de même puissance se ressemblent.
- Sous 900 W environ, les appareils ne sont pas étudiés un par un.
- L'empreinte d'eau du lave-vaisselle vient d'une seule machine ; la vôtre peut se remplir autrement.
- Les premiers jours sont les moins précis.

## License

MIT
