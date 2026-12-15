# Claude Code sur téléphone

Un environnement **Claude Code** complet sur ton téléphone Android, avec **Termux** et une interface tactile dans le navigateur. Tu peux aussi y installer **[Assistant IA](https://github.com/scalariapp-byte/assistant-ia)**.

| Onglet | Ce qu'il fait |
|---|---|
| **Claude** | Discute avec Claude Code dans un projet : il lit, modifie et lance du code. Il retient la conversation par projet. |
| **Projets** | Crée un projet (avec `git init`) ou clone un dépôt GitHub. |
| **Terminal** | Lance une commande dans le projet (`git status`, `npm test`…). |
| **Assistant IA** | Installe, met à jour, démarre et ouvre Assistant IA. |
| **Réglages** | Versions installées, connexion à Claude (compte ou clé API), mises à jour en un bouton. |

## Installation

1. Installe **Termux** depuis [F-Droid](https://f-droid.org/packages/com.termux/) ou [GitHub](https://github.com/termux/termux-app/releases). La version du Play Store est trop ancienne.
2. *(Facultatif)* Installe aussi **Termux:API** (pour ouvrir le navigateur tout seul) et **Termux:Widget** (raccourcis sur l'écran d'accueil).
3. Dans Termux, colle :

```bash
pkg update -y && pkg upgrade -y -o Dpkg::Options::=--force-confnew && pkg install -y git && git clone https://github.com/scalariapp-byte/Claude-code-sur-t-l-phone-.git ~/claude-telephone && bash ~/claude-telephone/install.sh --assistant
```

La première ligne met tout Termux à jour : sans elle, git peut s'arrêter sur `CANNOT LINK EXECUTABLE … libcrypto.so` (paquets à moitié à jour).

Retire `--assistant` si tu ne veux pas Assistant IA tout de suite : tu pourras l'installer depuis l'onglet **Assistant IA**.

4. Connecte ton compte Claude une fois : tape `claude`, suis la connexion, puis `/exit`.
   Tu peux aussi coller une clé API dans **Réglages**.
5. Ouvre l'interface :

```bash
claude-tel
```

Elle s'ouvre dans le navigateur à l'adresse `http://127.0.0.1:8765/`. Dans Chrome, « Ajouter à l'écran d'accueil » en fait une appli.

### Comment Claude Code tourne sur Android

Claude Code n'existe pas en version Android. L'installation le met donc dans un petit Ubuntu (proot-distro) : compte 5 à 10 minutes la première fois. La commande `claude` de Termux le lance là-bas, avec ton dossier Termux, tes projets et ta connexion partagés. Pour toi, rien ne change.

Pour réinstaller ou mettre à jour Claude Code seul : `bash ~/claude-telephone/scripts/installer-claude.sh`.

## Commandes

| Commande | |
|---|---|
| `claude-tel` | Démarre l'interface et l'ouvre |
| `claude-tel stop` | Arrête l'interface |
| `assistant-ia` | Démarre Assistant IA et l'ouvre (`http://127.0.0.1:8090/`) |
| `claude` | Claude Code dans le terminal, comme sur un PC |
| `ouvrir <adresse>` | Ouvre une adresse dans le Chrome principal |

Les pages s'ouvrent dans le **Chrome principal**, même si le téléphone a une copie de Chrome (« appli double »). Pour un autre navigateur, écris son nom de paquet Android dans `~/.claude-telephone/navigateur` (par exemple `org.mozilla.firefox`), ou `choix` pour qu'Android demande.

Pour ouvrir Assistant IA comme une appli, **sans la barre de Chrome** : ouvre `http://127.0.0.1:8090/` dans Chrome, menu ⋮ → **Ajouter à l'écran d'accueil** (ou **Installer l'appli**). Même chose pour l'interface (`claude-tel`).

Avec Termux:Widget, les raccourcis **Claude Code** et **Assistant IA** apparaissent dans le widget.

## Où sont les fichiers

| Dossier | |
|---|---|
| `~/projets` | Tes projets |
| `~/claude-telephone` | Ce dépôt (l'interface) |
| `~/assistant-ia` | Assistant IA |
| `~/.claude-telephone` | Réglages, jeton secret, journaux |

## Sécurité

L'interface n'écoute que le téléphone lui-même (`127.0.0.1`). Chaque demande doit porter un jeton secret (dans `~/.claude-telephone/jeton`), que `claude-tel` met dans l'adresse. Les autres applis du téléphone ne peuvent donc pas lancer de commandes.

Le mode **Tout autoriser** laisse Claude lancer n'importe quelle commande sans demander : à réserver aux projets où tu n'as rien à perdre.

## Bon à savoir

- Pendant que l'interface tourne, `claude-tel` garde Termux éveillé (`termux-wake-lock`) pour qu'Android ne coupe pas Claude au milieu d'une tâche. `claude-tel stop` le libère.
- Assistant IA a été pensé pour un PC : sur téléphone, sa mise en page est celle d'un ordinateur, et les fonctions propres à Windows (fenêtres, mode jeu, Blender) restent inactives. Journal, projets, tokens, conversations et GitHub marchent.
