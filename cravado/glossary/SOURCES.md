# Sources: EN to PT-BR technical glossary

Researched 2026-10-21 with WebSearch/WebFetch only. Raw .po/.ts files were read as text from raw GitHub/GitLab URLs and parsed in memory. Nothing was saved or run. PDFs came through WebFetch and were turned into text with pdftotext.

Every `source` ID in `glossary.csv` resolves to a row below.

**Verdict scale:** A = authoritative BR usage. B = good, consistent BR usage with known slips. C = usable with care. D = weak, a pointer only.

## Mined sources (cited in glossary.csv)

| ID | Source | URL | Licence / reuse | Variant | Domain | Size | Verdict | Machine-readable |
|---|---|---|---|---|---|---|---|---|
| tc2000-em1-a05 … a18, tc2000-em1-index | Telecurso 2000 Profissionalizante, *Elementos de Máquinas* vol. 1 (SENAI-SP / Fundação Roberto Marinho, Ed. Globo 1995/97), via the Biblioteca Virtual do Estudante Brasileiro. Lessons: a05 pinos e cupilhas, a06 parafusos I, a07 parafusos II, a08 parafusos III, a10 porcas, a11 arruelas, a12 anéis elásticos, a13 chavetas, a15 buchas, a17 mancais, a18 rolamentos I. `index` is the lesson list (molas, guias). | index: https://www.fabricadoprojeto.com.br/2010/07/apostilas-de-elementos-de-maquinas-i-do-telecurso-2000 ; files: https://fabioferrazdr.wordpress.com/wp-content/uploads/2008/09/<lesson>.pdf | Copyright Fundação Roberto Marinho; free online for students. Quote terms, do not republish the PDFs. | PT-BR | Fasteners, keys, pins, bushings, bearings, springs | 22 lessons, 11 mined (~19k words) | **A**: the shop-school standard Brazilian machinists learn from | No (PDF) |
| tc2000-em2-a27 … a39, tc2000-em2-index | Telecurso 2000, *Elementos de Máquinas* vol. 2. Lessons: a27 eixos e árvores, a28 polias e correias, a31 roscas de transmissão, a32 engrenagens I, a33 engrenagens II, a39 acoplamento. `index` covers correntes and came. | https://fabricadoprojeto.com.br/en/tag/came (index); files as above | as above | PT-BR | Shafts, belts, gears, couplings, lead screws | 18 lessons, 6 mined | **A** | No |
| weg-50032749 | WEG, *Motores Elétricos: Guia de Especificação* (code 50032749) | https://static.weg.net/medias/downloadcenter/h32/hc5/WEG-motores-eletricos-guia-de-especificacao-50032749-brochure-portuguese-web.pdf | WEG copyright; free download | PT-BR | Motors, drives, electrical | ~440 kB of text | **A**: Brazil's largest motor maker | No |
| nsk-abc-01 / -08 / -09 / -11 / -index | NSK Americas, "Rolamentos ABC" knowledge centre: ch.1 fundamentos, ch.8 ajustes e folga interna, ch.9 pré-carga, ch.11.2 montagem; `index` = chapter titles | https://www.nsk.com/am-pt/tools-resources/knowledge-center/bearing-abcs/ | NSK copyright; public web | PT-BR (confirmed: "registradas", "manuseio", pt_BR links) | Bearings, fits, mounting tools, measuring | 23 chapters, 5 read | **A** | No (HTML) |
| ciser-escala | Ciser (Brazil's largest fastener maker), "Escala 1:1 Produtos" gauge sheet | https://www.ciser.com.br/userfiles/downloads/gabarito-escala-1-1-ciser.pdf | Ciser copyright; free download | PT-BR | Fasteners (trade names) | ~52 kB of text | **A** for trade names (product names are in all caps) | No |
| ifsc-parafusos | IFSC Araranguá, "Parafusos" slides (D. Bitencourt) | https://wiki.ifsc.edu.br/images/2/20/PARAFUSOS_III.pdf | Educational, IFSC | PT-BR | Screw geometry | ~20 slides | **A-** | No |
| fp-ajustes | Fábrica do Projeto, tolerance/fit worksheet page ("livre, deslizante, rotativo, forçado, prensado") | https://aplicativos.fabricadoprojeto.com.br/produto/planilha-selecao-tolerancia-ajustes-base-h7-h8-h11/ | Commercial page | PT-BR | Fit names (shop vocabulary) | one sentence | **B**: names only, no H7/x6 pairs | No |
| orca-po | OrcaSlicer `OrcaSlicer_pt_BR.po` (translator Alexandre Folle de Menezes, revised 2026-10-17) | https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/localization/i18n/pt_BR/OrcaSlicer_pt_BR.po | AGPL-3.0 (repo LICENSE.txt). Terms are facts, so reusing single terms is fine. | PT-BR | 3D printing, CAD cut tool | 1.4 MB; 5,555 short pairs | **B+**: the most careful slicer translation | **Yes (.po)** |
| prusa-po | PrusaSlicer `PrusaSlicer_pt_BR.po` | https://raw.githubusercontent.com/prusa3d/PrusaSlicer/master/resources/localization/pt_BR/PrusaSlicer_pt_BR.po | AGPL-3.0 | PT-BR | 3D printing | 674 kB; 1,999 short pairs; many msgstr empty | **B-**: some literal choices ("Passar ferro", "Estrado") | **Yes (.po)** |
| bambu-po | Bambu Studio `BambuStudio_pt_BR.po` | https://raw.githubusercontent.com/bambulab/BambuStudio/master/bbl/i18n/pt_BR/BambuStudio_pt_BR.po | AGPL-3.0 | PT-BR | 3D printing | large | **C**: clear MT errors (Thread→Discussão, Travel→Viagem, Ironing→Engomar, nozzle→bocal) | **Yes (.po)** |
| kicad-po | KiCad `translation/pofiles/pt_BR.po` | https://gitlab.com/kicad/code/kicad/-/raw/master/translation/pofiles/pt_BR.po | GPL-3.0-or-later (LICENSE.README) | PT-BR | PCB, electronics | 8,556 short pairs | **B**: good core (trilha, ilha, furo passante, máscara de solda, serigrafia); slips: Plating→Platina, Switch→Comuta, Edge Cuts→Cortes da rebarba, Keepout→Manter fora, Current→Atual | **Yes (.po)** (also on Weblate: hosted.weblate.org/projects/kicad) |
| fc-br | FreeCAD `*_pt-BR.ts`: PartDesign, TechDraw, Sketcher, Part, Material, Gui | https://github.com/FreeCAD/FreeCAD/tree/main/src/Mod/PartDesign/Gui/Resources/translations (same pattern per module) | LGPL-2.1 | PT-BR | CAD, drawing | ~950 short pairs per module | **C+**: good for rebaixo, escarear, chanfro, rosca, folga; wrong for Draft→Projeto, Pocket→Perfuração, Sketch→Desenho, Pitch→Passo do dente | **Yes (Qt .ts XML)**; Crowdin: crowdin.com/project/freecad |
| fc-pt | FreeCAD `*_pt-PT.ts` (same modules) | same folders | LGPL-2.1 | **PT-PT** | Used only to spot PT-PT words and for a few BR-neutral terms | ~940 pairs | **C** for BR (pitfall detector) | **Yes (.ts)** |
| fc-cam | FreeCAD `CAM_pt-BR.ts` | https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/src/Mod/CAM/Gui/Resources/translations/CAM_pt-BR.ts | LGPL-2.1 | PT-BR | CNC/CAM | small, many untranslated | **D**: Climb→Subir, Stock→Padrão, Step over→Avançar, Spindle→Eixo motor | **Yes (.ts)** |
| lasergrbl | LaserGRBL `*.pt-BR.resx` (Strings, MainForm, RasterToLaserForm, SettingsForm…) | https://github.com/arkypita/LaserGRBL/tree/master/LaserGRBL | GitHub API reports NOASSERTION; the project says GPLv3 (check) | PT-BR | Laser engraving/cutting | 31 resx files | **B** for laser UI words | **Yes (.resx XML)** |
| ufam-solda / ufam-proto | UFAM Faculdade de Tecnologia lab guides: "Estação de Solda" (2024) and "Protoboard" (2024) | https://labsdtec.ufam.edu.br/frontend/web/manuais/ | Educational | PT-BR | Soldering, breadboard | ~700 and ~1,100 words | **A-** for bench vocabulary | No |
| calculover-ptbr | calculover.com PT-BR bolt-circle calculator | https://calculover.com/pt-br/construction-diy/metalworking/bolt-circle-layout/ | Commercial | PT-BR (probably machine-assisted) | Bolt circle | 1 page | **D** | No |
| ml-ciser | Mercado Livre store listings of Ciser parts, seen as search snippets ("Parafuso Allen Inox Ciser…", "Porca Travante M6… Parlock", "Arruela Lisa Inox") | https://www.mercadolivre.com.br/pagina/vbsuprimentosindustriais | Public listings | PT-BR | Fastener trade names | snippets | **C**: real shop-counter usage, unverified pages | No |
| ws-fasteners | Search snippets: buscape.com.br (Allen = sextavado interno), itatiaia.com.br, pt.rs-online / indexfix (PT-PT "anilhas", "binário", "rebaixo TX") | https://www.buscape.com.br/busca/parafuso ; https://www.indexfix.com/ | n/a | mixed BR/PT | Head and drive types, PT-PT pitfalls | snippets | **D** | No |
| ws-stepper | Search snippets: UFOPA (motores de passo em CNC), UTFPR TCC (servomotores com encoder), BR shop listing "Castanha T8… Anti Folga… Fuso Trapezoidal Router CNC", igus | https://www.ufopa.edu.br/anaisdajornada/3/resumo/169/acionamento-de-motores-de-passo-para-implementacao-em-cnc ; https://www.escorregaopreco.com.br/ofertas/shopee/7515171 | n/a | PT-BR | Stepper and linear motion | snippets | **C-** | No |
| ws-standoff | Search snippets for M3 brass hex standoffs (rs-online PT pages leak Spanish: "Aislador", "separadores") | https://pt.rs-online.com/web/p/separadores/1058268 | n/a | PT-PT/ES mix | Standoffs | snippets | **D** | No |
| ws-fresamento | Search snippets quoting UFSC/USP/ABCM/ABM milling papers (fresa de topo, concordante/discordante, avanço por dente, sobrematerial, cavaco) | https://edisciplinas.usp.br/mod/resource/view.php?id=4633385 ; https://abmproceedings.com.br/ | Academic | PT-BR | Milling | snippets | **B-** (quoted verbatim, pages not opened) | No |
| ws-ufv | UFV paper on bearing rings ("usinagem de desbaste e acabamento") | https://www.locus.ufv.br/bitstream/123456789/14085/1/307-1830-1-PB.pdf | Academic | PT-BR | Machining | snippet | **C** | No |
| ws-abf | abf.store SKF product pages ("Rolamento autocompensador de rolos") | https://www.abf.store/s/pt/rolamentos/23024-2RS5-VT143B-SKF/1270860 | Commercial | PT (variant unclear) | Bearings | snippet | **C** | No |
| ws-nbr6158 | Summaries of ABNT NBR 6158 (tolerâncias e ajustes): ajuste com folga / com interferência / incerto; dimensão nominal | https://www.normas.com.br/visualizar/abnt-nbr-nm/5275/abnt-nbr6158-sistema-de-tolerancias-e-ajustes | The NBR itself is paid | PT-BR | Fits | snippets | **B-** | No |
| ws-desenho | Course plans (CEFET-MG, IFPB, IFCE, UFU) that list NBR 10067/10126/12298 and cut types (corte total, meio corte, corte parcial), seen as snippets | https://www.eng-automacao.araxa.cefetmg.br/wp-content/uploads/sites/152/2024/07/PlanoEnsino-Desenho-T%C3%A9cnico.pdf | Educational | PT-BR | Technical drawing | snippets | **C** | No |
| ws-laser-capes | eduCAPES record on laser cutting MDF (foco, exaustão) | https://educapes.capes.gov.br/handle/capes/1113475?mode=full | Educational | PT-BR | Laser | snippet | **C** | No |
| cravado-ui | The cravado tool's own hand-written PT text. Cited only for words cravado already uses and no source confirmed: ajuste localizado, centro a centro, torre, zona de exclusão, como está deitado | local | n/a | PT-BR | various | 5 words | **unverified**: every row citing it carries `check` | n/a |
| unsourced | The researcher's own knowledge. No fetched source contained the term. | none | n/a | PT-BR (intended) | various | 58 rows | **unverified**: every such row carries `check`. Confirm with a Brazilian machinist or electrician, or with Furstenau/NBR. | n/a |

## Found but not mined

| Source | URL | Status | Notes |
|---|---|---|---|
| IEC Electropedia (IEV, IEC 60050) | https://www.electropedia.org | **Returned 403 to WebFetch.** Not read. | Has Portuguese equivalents in some areas. **Whether they are PT-PT (IPQ) or PT-BR (COBEI) is unverified.** Expect PT-PT. Machine-readable only via IEC's paid exports. Open it in a browser to check. |
| VIM 2012, 1ª edição luso-brasileira (Inmetro, JCGM 200:2012) | https://edisciplinas.usp.br/mod/resource/view.php?id=2543798 (copy); adopted by Portaria Inmetro 232/2012 | Found, not mined | Reproduction allowed with citation. Metrology concepts only (incerteza, exatidão), no instruments such as paquímetro. Luso-Brazilian, so it marks BR/PT variants. |
| Inmetro VIML (legal metrology vocabulary) | https://www.gov.br/inmetro/pt-br/acesso-a-informacao/perguntas-frequentes/metrologia-legal/vocabulario-internacional-de-termos-de-metrologia-legal-viml/vocabulario_dimel-1.pdf | Found, not mined | Legal metrology, low relevance. |
| SKF *Rolamentos* general catalogue PT-BR (10000/2 PT-BR) | https://cdn.skfmediahub.skf.com/api/public/0901d19680416a2b/pdf_preview_medium/0901d19680416a2b_pdf_preview_medium.pdf | Over WebFetch's 10 MB limit | The best bearing source if opened by hand. |
| Ciser *Catálogo Geral 2026* | https://www.ciser.com.br/userfiles/downloads/catalogo-geral-2026-baixa-compactado.pdf | 404 at fetch time | Linked from ciser.com.br; try again later. |
| ABNT NBR 10067 / 8403 / 10126 / 12298 / 6158; newer NBR 16752, 16861, 17006, 17067, 17068 (desenho técnico, 2020+) | https://www.normas.com.br | **Paid** (also copyright-protected; an IFSC copy exists but should not be reused) | Note that NBR 10067/10126 have been superseded by the 16xxx/17xxx series. |
| ABNT glossaries in committee CB-004 (máquinas e equipamentos mecânicos) | https://www.normas.com.br/produto/normas-brasileiras-e-mercosul/pesquisar/cb-004/maquinas-e-equipamentos-mecanicos/palavra/2593/1 | Paid | Multilingual NBR glossaries exist (e.g. NBR 10723, woodworking machines). |
| WEG *Guia Prático de Treinamento Técnico Comercial* | https://docente.ifsc.edu.br/rafael.grebogi/MaterialDidatico/Eletromecanica/Eletricidade%20Industrial%20(OLD)/WEG-guia-pratico-de-treinamento-de-motores-eletricos-50009256-guia-rapido-portugues-br.pdf | Not mined | Shorter version of the WEG guide. |
| ProZ mechanical-engineering glossary (crowd) | https://glg.proz.com/glossary-translations/portuguese-to-english-translations/mechanics-mech-engineering | Not mined | Crowd-sourced, mixed PT-PT/BR, uneven. |
| nacaofluente "Inglês para engenharia mecânica" apostila | https://nacaofluente.com/download/4414 | Not opened | A–V glossary. |

## Not consulted

- Furstenau, *Dicionário de Termos Técnicos Inglês-Português* (paid print).
- *Michaelis Dicionário Técnico* (paid).
- The PT-BR UIs of Fusion 360 and SolidWorks (closed source; no translation files are public).
- Weblate glossary exports (TBX/CSV) for KiCad. Weblate can export the project glossary as TBX. It was not fetched.

## PT-PT pitfalls seen in the sources

| BR | PT-PT | Evidence |
|---|---|---|
| arquivo | ficheiro | FreeCAD Gui pt-BR / pt-PT |
| tela | ecrã | FreeCAD Gui |
| salvar | guardar | FreeCAD Gui |
| excluir | apagar | FreeCAD Gui |
| baixar | transferir | FreeCAD Gui |
| seção | secção | FreeCAD PartDesign/TechDraw |
| filete (fillet) | boleado | FreeCAD |
| aresta (edge) | borda | FreeCAD |
| linha de anotação | linha de chamada | FreeCAD TechDraw (here PT-PT matches BR shop usage better; check) |
| página | folha de desenho | FreeCAD TechDraw |
| ângulo de saída (draft) | "Calado do Navio" (a ship's draft: MT error) | FreeCAD pt-PT |
| arruela | anilha | rs-online PT snippet (check) |
| torque / conjugado | binário | rs-online PT snippet (check) |
| mouse | rato | not seen in the sources (check) |
| Spanish leaks | "Aislador", "separadores" on pt.rs-online | rs-online |
