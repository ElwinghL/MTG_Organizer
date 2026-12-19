// Liens [[Cartes/Nom]] des commentaires Python vers les notes du vault (vault/Cartes/<Nom>.md) :
// clic = note dans l'éditeur, survol = début de la note + lien « Aperçu Obsidian », complétion des noms.
"use strict";
const vscode = require("vscode");
const fs = require("fs");
const path = require("path");
const { liensDeLigne, saisieEnCours, extrait } = require("./liens.js");

// Même réglage que l'extension px39n.obsidianpreview, sinon le vault du dépôt ouvert
function dossierCartes(doc) {
    const reglage = vscode.workspace.getConfiguration("obsidianPreview").get("vaultPath");
    const racine = vscode.workspace.getWorkspaceFolder(doc.uri);
    const vault = reglage || (racine ? path.join(racine.uri.fsPath, "vault") : null);
    return vault ? path.join(vault, "Cartes") : null;
}

function notePour(doc, nom) {
    const dir = dossierCartes(doc);
    return dir ? path.join(dir, nom + ".md") : null;
}

function activate(context) {
    const python = { language: "python" };

    context.subscriptions.push(vscode.languages.registerDocumentLinkProvider(python, {
        provideDocumentLinks(doc) {
            const out = [];
            for (let i = 0; i < doc.lineCount; i++) {
                for (const l of liensDeLigne(doc.lineAt(i).text)) {
                    const note = notePour(doc, l.nom);
                    if (!note || !fs.existsSync(note)) continue;      // note absente : le survol l'explique
                    const lien = new vscode.DocumentLink(new vscode.Range(i, l.debut, i, l.fin), vscode.Uri.file(note));
                    lien.tooltip = "Ouvrir la note du vault";
                    out.push(lien);
                }
            }
            return out;
        },
    }));

    context.subscriptions.push(vscode.languages.registerHoverProvider(python, {
        provideHover(doc, pos) {
            const l = liensDeLigne(doc.lineAt(pos.line).text)
                .find(x => pos.character >= x.debut && pos.character <= x.fin);
            if (!l) return null;
            const note = notePour(doc, l.nom);
            const md = new vscode.MarkdownString();
            if (!note || !fs.existsSync(note)) {
                md.appendMarkdown(`**${l.nom}** : pas de note dans le vault (nom à vérifier, ou vault à relancer).`);
            } else {
                const arg = encodeURIComponent(JSON.stringify([note]));
                md.isTrusted = { enabledCommands: ["liensVault.apercu"] };
                md.appendMarkdown(extrait(fs.readFileSync(note, "utf8")));
                md.appendMarkdown(`\n\n---\n[Aperçu Obsidian](command:liensVault.apercu?${arg})`);
            }
            return new vscode.Hover(md, new vscode.Range(pos.line, l.debut, pos.line, l.fin));
        },
    }));

    context.subscriptions.push(vscode.languages.registerCompletionItemProvider(python, {
        provideCompletionItems(doc, pos) {
            const avant = doc.lineAt(pos.line).text.slice(0, pos.character);
            const tape = saisieEnCours(avant);
            const dir = dossierCartes(doc);
            if (tape === null || !dir || !fs.existsSync(dir)) return [];
            const ferme = doc.lineAt(pos.line).text.slice(pos.character).startsWith("]]");
            const zone = new vscode.Range(pos.line, pos.character - tape.length, pos.line, pos.character);
            return fs.readdirSync(dir).filter(f => f.endsWith(".md")).map(f => {
                const nom = f.slice(0, -3);
                const item = new vscode.CompletionItem(nom, vscode.CompletionItemKind.Reference);
                item.range = zone;
                item.insertText = ferme ? nom : nom + "]]";
                return item;
            });
        },
    }, "/"));

    // obsidian-preview.open prévisualise l'éditeur actif : la note est d'abord ouverte, à côté du code
    context.subscriptions.push(vscode.commands.registerCommand("liensVault.apercu", async note => {
        await vscode.window.showTextDocument(vscode.Uri.file(note), { viewColumn: vscode.ViewColumn.Beside });
        await vscode.commands.executeCommand("obsidian-preview.open");
    }));
}

module.exports = { activate, deactivate() {} };
