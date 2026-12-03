"""Cria o config.xlsx do zero (só precisa rodar se apagar a planilha)."""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

AZUL = PatternFill("solid", fgColor="1F4E78")
BRANCO = Font(bold=True, color="FFFFFF")

PECAS = [
    ["Sim", "Placa de vídeo", "RX 9060 XT 16GB", "rx 9060 xt 16gb", "9060 xt|9060xt ; 16gb|16 gb|16g",
     "8gb|pc gamer|computador|notebook|kit|usad|recondicion|vitrine|open box|seminov",
     4000, 10, "Placa de vídeo, 2 ou 3 fans, qualquer marca"],
    ["Sim", "Memória RAM", "RAM 8GB DDR4", "memoria ram ddr4 8gb", "ddr4 ; 8gb|8 gb ; memoria",
     "sodimm|so-dimm|notebook|ddr5|ddr3|2x4|16gb|32gb|usad|recondicion|pc gamer|computador|ecc|servidor|registrad|poweredge|proliant",
     420, 10, "1 pente de 8GB, desktop"],
    ["Sim", "Memória RAM", "RAM 16GB DDR4", "memoria ram ddr4 16gb", "ddr4 ; 16gb|16 gb|2x8 ; memoria",
     "sodimm|so-dimm|notebook|ddr5|ddr3|32gb|usad|recondicion|pc gamer|computador|placa de video|ecc|servidor|registrad|poweredge|proliant",
     850, 10, "1 pente de 16GB ou kit 2x8, desktop"],
    ["Sim", "SSD", "SSD 500GB", "ssd 500gb", "ssd ; 480gb|480 gb|500gb|500 gb|512gb|512 gb",
     "externo|portatil|portable|cartao|pendrive|usb|1tb|2tb|usad|recondicion|pc gamer|computador|notebook|case|gaveta|adaptador|xbox|game drive",
     600, 10, "NVMe ou SATA"],
]

LOJAS = [["KaBuM", "Sim"], ["Pichau", "Sim"], ["Terabyte", "Sim"], ["Amazon", "Sim"],
         ["Mercado Livre", "Sim"], ["Magazine Luiza", "Sim"], ["Magalu", "Sim"],
         ["Fast Shop", "Sim"], ["Casas Bahia", "Sim"], ["Inpower", "Sim"],
         ["Shopee", "Não"], ["AliExpress", "Não"]]

AJUDA = [
    "COMO USAR ESTA PLANILHA",
    "",
    "ABA PECAS: cada linha é uma peça que o robô procura.",
    "• Ativo: Sim = procura | Não = pausa (ex.: depois que você comprar).",
    "• Componente: o grupo onde a peça aparece no painel (Placa de vídeo, Memória RAM, SSD...).",
    "• Peça: nome que aparece no aviso.",
    "• Busca: o que o robô digita na busca das lojas.",
    "• Palavras obrigatórias: o título PRECISA ter. Grupos separados por ;  e opções separadas por |",
    "     Ex.: 9060 xt|9060xt ; 16gb|16 gb  = precisa ter (9060 xt OU 9060xt) E (16gb OU 16 gb)",
    "• Palavras proibidas: se o título tiver QUALQUER uma (separadas por |), ignora.",
    "• Preço máximo: avisa sempre que achar por esse valor ou menos (preço no Pix/à vista).",
    "• Desconto mínimo vs normal: também avisa se ficar X% abaixo do preço normal que o robô aprendeu",
    "     (o robô precisa de 3 dias de histórico pra saber o preço normal).",
    "",
    "ABA LOJAS: só avisa ofertas dessas lojas com 'Sim'. Mude pra 'Não' para bloquear.",
    "",
    "ABA CANAIS: canais públicos de promoção do Telegram que o robô lê (o nome depois de t.me/).",
    "     Pra adicionar um canal, ponha o nome dele e Ativo = Sim. O canal precisa ser público.",
    "",
    "Sem acento e maiúsculas: o robô ignora acentos e maiúsculas, escreva como quiser.",
    "Depois de mudar: salve e suba o arquivo no GitHub (veja COMO_USAR.md).",
]


def cabecalho(ws, titulos, larguras):
    ws.append(titulos)
    for i, (c, w) in enumerate(zip(ws[1], larguras), start=1):
        c.fill, c.font = AZUL, BRANCO
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"


wb = Workbook()
ws = wb.active
ws.title = "Pecas"
cabecalho(ws, ["Ativo", "Componente", "Peça", "Busca", "Palavras obrigatórias", "Palavras proibidas",
               "Preço máximo (R$)", "Desconto mínimo vs normal (%)", "Observação"],
          [8, 16, 20, 24, 38, 60, 14, 16, 34])
for linha in PECAS:
    ws.append(linha)
for r in ws.iter_rows(min_row=2, min_col=7, max_col=7):
    r[0].number_format = '"R$" #,##0.00'
dv = DataValidation(type="list", formula1='"Sim,Não"', allow_blank=False)
ws.add_data_validation(dv)
dv.add("A2:A100")

wl = wb.create_sheet("Lojas")
cabecalho(wl, ["Loja (como aparece no site)", "Confiável?"], [30, 12])
for linha in LOJAS:
    wl.append(linha)
dv2 = DataValidation(type="list", formula1='"Sim,Não"')
wl.add_data_validation(dv2)
dv2.add("B2:B100")

wc = wb.create_sheet("Canais")
cabecalho(wc, ["Canal do Telegram (@)", "Loja (se o canal for de uma loja só)", "Ativo"], [26, 34, 10])
for linha in [["pichauofertas", "Pichau", "Sim"], ["promobit", "", "Sim"], ["hardmob_promo", "", "Sim"],
              ["nerdofertas", "", "Sim"], ["ofertasgamer", "", "Sim"], ["cuponomia", "", "Sim"]]:
    wc.append(linha)
dv3 = DataValidation(type="list", formula1='"Sim,Não"')
wc.add_data_validation(dv3)
dv3.add("C2:C100")

wa = wb.create_sheet("Ajuda")
wa.column_dimensions["A"].width = 110
for t in AJUDA:
    wa.append([t])
wa["A1"].font = Font(bold=True, size=14)

wb.save("config.xlsx")
print("config.xlsx criado")
