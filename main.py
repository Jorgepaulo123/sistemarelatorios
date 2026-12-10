#!/usr/bin/env python3
"""Aplicação Flask para preencher e exportar o relatório semanal em PDF."""

from __future__ import annotations

import datetime as dt
import io
from pathlib import Path
from xml.sax.saxutils import escape

from flask import Flask, render_template, request, send_file
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

APP_DIR = Path(__file__).resolve().parent
LOGO_PATH = APP_DIR / "logotipo.png"
DIAS = (
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
)
ATIVIDADES_POR_DIA = 3
TOTAL_ATIVIDADES = len(DIAS) * ATIVIDADES_POR_DIA
DIRECAO_PADRAO = "Hardware e Análise de Sistemas e Programação"

VERMELHO = colors.HexColor("#c91525")
ESCURO = colors.HexColor("#20242c")
CINZENTO = colors.HexColor("#667085")
LINHA = colors.HexColor("#e5e7eb")
FUNDO = colors.HexColor("#f7f8fa")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


def segunda_da_semana(data: dt.date) -> dt.date:
    return data - dt.timedelta(days=data.weekday())


def data_semana(valor: str) -> dt.date:
    return dt.date.fromisoformat(valor)


def montar_dias(inicio: dt.date, atividades: list[dict[str, str]]) -> list[dict]:
    dias = []
    for indice, nome in enumerate(DIAS):
        linhas = []
        for linha in range(ATIVIDADES_POR_DIA):
            atividade_indice = indice * ATIVIDADES_POR_DIA + linha
            linhas.append(
                {
                    "indice": atividade_indice,
                    "descricao": atividades[atividade_indice]["descricao"],
                    "direcao": atividades[atividade_indice]["direcao"],
                }
            )
        data_dia = inicio + dt.timedelta(days=indice)
        dias.append(
            {
                "nome": nome,
                "data": data_dia.isoformat(),
                "data_formatada": data_dia.strftime("%d/%m/%Y"),
                "atividades": linhas,
            }
        )
    return dias


def criar_pdf(
    responsavel: str,
    inicio: dt.date,
    dias: list[dict],
) -> bytes:
    buffer = io.BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=20 * mm,
        title="Relatório Semanal - Yao Informática",
        author="Yao Informática",
    )
    estilos = getSampleStyleSheet()
    estilos.add(
        ParagraphStyle(
            name="TituloRelatorio",
            parent=estilos["Title"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=23,
            textColor=VERMELHO,
            alignment=TA_LEFT,
            spaceAfter=2,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="SubtituloRelatorio",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=CINZENTO,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="TextoTabela",
            parent=estilos["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=ESCURO,
            spaceAfter=0,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="CabecalhoTabela",
            parent=estilos["TextoTabela"],
            fontName="Helvetica-Bold",
            textColor=colors.white,
        )
    )
    estilos.add(
        ParagraphStyle(
            name="TextoPequeno",
            parent=estilos["BodyText"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=CINZENTO,
            alignment=TA_CENTER,
        )
    )

    cabecalho = []
    if LOGO_PATH.is_file():
        imagem = Image(str(LOGO_PATH), width=25 * mm, height=20 * mm)
        imagem.hAlign = "LEFT"
        cabecalho.append(imagem)
    titulo = [
        Paragraph("RELATÓRIO SEMANAL", estilos["TituloRelatorio"]),
        Paragraph(
            "Direção de Hardware, Análise de Sistemas e Programação",
            estilos["SubtituloRelatorio"],
        ),
    ]
    topo = Table([[cabecalho, titulo]], colWidths=[30 * mm, 144 * mm])
    topo.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 1.5, VERMELHO),
            ]
        )
    )

    fim = inicio + dt.timedelta(days=len(DIAS) - 1)
    informacao = Table(
        [
            [
                Paragraph("<b>Responsável / Técnico</b>", estilos["TextoTabela"]),
                Paragraph(escape(responsavel), estilos["TextoTabela"]),
            ],
            [
                Paragraph("<b>Semana</b>", estilos["TextoTabela"]),
                Paragraph(
                    f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y}",
                    estilos["TextoTabela"],
                ),
            ],
        ],
        colWidths=[43 * mm, 131 * mm],
    )
    informacao.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), FUNDO),
                ("BOX", (0, 0), (-1, -1), 0.5, LINHA),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, LINHA),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    linhas = [
        [
            Paragraph("Dia", estilos["CabecalhoTabela"]),
            Paragraph("Data", estilos["CabecalhoTabela"]),
            Paragraph("Descrição das actividades", estilos["CabecalhoTabela"]),
            Paragraph("Direção", estilos["CabecalhoTabela"]),
        ]
    ]
    grupos = []
    for dia in dias:
        inicio_grupo = len(linhas)
        preenchidas = [
            atividade
            for atividade in dia["atividades"]
            if atividade["descricao"].strip()
        ]
        if not preenchidas:
            preenchidas = [{"descricao": "", "direcao": ""}]
        for atividade in preenchidas:
            linhas.append(
                [
                    Paragraph(escape(dia["nome"]), estilos["TextoTabela"]),
                    Paragraph(escape(dia["data_formatada"]), estilos["TextoTabela"]),
                    Paragraph(
                        escape(atividade["descricao"]).replace("\n", "<br/>"),
                        estilos["TextoTabela"],
                    ),
                    Paragraph(
                        escape(atividade["direcao"]).replace("\n", "<br/>"),
                        estilos["TextoTabela"],
                    ),
                ]
            )
        grupos.append((inicio_grupo, len(linhas) - 1))

    tabela_atividades = LongTable(
        linhas,
        colWidths=[36 * mm, 25 * mm, 82 * mm, 31 * mm],
        repeatRows=1,
        hAlign="LEFT",
    )
    estilos_tabela = [
        ("BACKGROUND", (0, 0), (-1, 0), VERMELHO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.5, LINHA),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINHA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
    for grupo_indice, (inicio_grupo, fim_grupo) in enumerate(grupos):
        if grupo_indice % 2 == 0:
            estilos_tabela.append(
                ("BACKGROUND", (0, inicio_grupo), (-1, fim_grupo), FUNDO)
            )
        estilos_tabela.append(
            ("TEXTCOLOR", (0, inicio_grupo), (1, fim_grupo), VERMELHO)
        )
    tabela_atividades.setStyle(TableStyle(estilos_tabela))

    assinaturas = Table(
        [["", "", ""]],
        colWidths=[69 * mm, 36 * mm, 69 * mm],
        rowHeights=[14 * mm],
    )
    assinaturas.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (0, 0), 0.7, CINZENTO),
                ("LINEABOVE", (2, 0), (2, 0), 0.7, CINZENTO),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ]
        )
    )
    rotulos_assinaturas = Table(
        [
            [
                Paragraph("Assinatura do Técnico", estilos["TextoPequeno"]),
                "",
                Paragraph("Visto da Direção", estilos["TextoPequeno"]),
            ]
        ],
        colWidths=[69 * mm, 36 * mm, 69 * mm],
    )

    def rodape(canvas, _documento):
        canvas.saveState()
        canvas.setStrokeColor(LINHA)
        canvas.setLineWidth(0.6)
        canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(CINZENTO)
        canvas.drawString(18 * mm, 9 * mm, "Yao Informática · Relatório semanal")
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Página {_documento.page}")
        canvas.restoreState()

    conteudo = [
        topo,
        Spacer(1, 8 * mm),
        informacao,
        Spacer(1, 7 * mm),
        tabela_atividades,
        Spacer(1, 15 * mm),
        assinaturas,
        rotulos_assinaturas,
    ]
    documento.build(conteudo, onFirstPage=rodape, onLaterPages=rodape)
    return buffer.getvalue()


@app.get("/")
def formulario():
    hoje = dt.date.today()
    inicio_padrao = segunda_da_semana(hoje)
    return render_template(
        "index.html",
        dias=montar_dias(
            inicio_padrao,
            [
                {"descricao": "", "direcao": DIRECAO_PADRAO}
                for _ in range(TOTAL_ATIVIDADES)
            ],
        ),
        responsavel="",
        semana_inicio=inicio_padrao.isoformat(),
        erro=None,
    )


@app.post("/")
def gerar_relatorio():
    responsavel = request.form.get("responsavel", "").strip()
    semana_inicio = request.form.get("semana_inicio", "").strip()
    atividades = [
        {
            "descricao": request.form.get(f"descricao_{indice}", "").strip(),
            "direcao": request.form.get(f"direcao_{indice}", "").strip(),
        }
        for indice in range(TOTAL_ATIVIDADES)
    ]
    erro = None

    if not responsavel:
        erro = "Indique o nome do responsável / técnico."
    elif len(responsavel) > 120:
        erro = "O nome do responsável não pode exceder 120 caracteres."
    elif any(len(item["descricao"]) > 500 for item in atividades):
        erro = "Cada descrição pode ter no máximo 500 caracteres."
    elif any(len(item["direcao"]) > 120 for item in atividades):
        erro = "Cada campo de direção pode ter no máximo 120 caracteres."
    elif not any(item["descricao"] for item in atividades):
        erro = "Registe pelo menos uma atividade antes de gerar o relatório."

    try:
        inicio = data_semana(semana_inicio)
    except ValueError:
        inicio = segunda_da_semana(dt.date.today())
        erro = erro or "Indique uma data válida para o início da semana."
    else:
        if inicio.weekday() != 0:
            erro = erro or "A data de início da semana deve ser uma segunda-feira."

    dias = montar_dias(inicio, atividades)
    if erro:
        return (
            render_template(
                "index.html",
                dias=dias,
                responsavel=responsavel,
                semana_inicio=inicio.isoformat(),
                erro=erro,
            ),
            400,
        )

    pdf = criar_pdf(responsavel, inicio, dias)
    return send_file(
        io.BytesIO(pdf),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"Relatorio_Semanal_{inicio:%Y-%m-%d}.pdf",
    )


@app.get("/logo")
def logo():
    if not LOGO_PATH.is_file():
        return "", 404
    return send_file(LOGO_PATH, mimetype="image/png", conditional=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
