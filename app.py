import os
import sys
from io import BytesIO
from datetime import datetime

from flask import Flask, render_template, request, send_file, jsonify
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER


def resource_path(relative_path):
    """
    Caminho para arquivos empacotados pelo PyInstaller
    """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


def runtime_dir():
    """
    Pasta real de execução do .exe ou do projeto
    """
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.abspath(".")


def encontrar_timbrado():
    """
    Procura o timbrado em múltiplos lugares.
    Prioriza arquivo externo ao lado do .exe.
    """
    candidatos = [
        os.path.join(runtime_dir(), "static", "timbrado.png"),
        resource_path(os.path.join("static", "timbrado.png")),
        os.path.join(os.path.abspath("."), "static", "timbrado.png"),
    ]

    for caminho in candidatos:
        if os.path.exists(caminho):
            return caminho

    return candidatos[0]


def escrever_log(mensagem):
    try:
        log_path = os.path.join(runtime_dir(), "log_timbrado.txt")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(mensagem + "\n")
    except Exception:
        pass


app = Flask(
    __name__,
    template_folder=resource_path("templates"),
    static_folder=resource_path("static")
)

# Pasta de saída dos PDFs ao lado do exe
app.config["UPLOAD_FOLDER"] = os.path.join(runtime_dir(), "pdfs")
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

TIMBRADO_PATH = encontrar_timbrado()

EMPRESA = {
    "nome": "RICK E BOMBOM PRODUÇÕES ARTÍSTICAS",
    "nome_completo": "RICK E BOMBOM - PRODUÇÕES ARTÍSTICAS LTDA",
    "cnpj": "53.402.243/0001-12",
    "endereco": "Rua Vicente de Carvalho, nº 1245",
    "cep": "16013-030",
    "bairro": "Bairro Hilda Mandarino",
    "cidade": "Araçatuba/SP",
}

FORMACOES = {
    "plano_bronze": "PLANO BRONZE (2 vozes + violão)",
    "plano_prata": "PLANO PRATA (2 vozes + violão + contrabaixo + bateria + teclado)",
    "plano_ouro": "PLANO OURO (2 vozes + violão + contrabaixo + bateria + teclado + sax/sanfona + percussão + guitarra)"
}


def formatar_valor(valor):
    try:
        texto = str(valor).replace("R$", "").replace(".", "").replace(",", ".").strip()
        valor_float = float(texto)
        return f"R$ {valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return f"R$ {valor}"


def obter_formacao(valor_formacao):
    return FORMACOES.get(valor_formacao, FORMACOES["plano_bronze"])


def tipo_contratante(dados):
    return dados.get("tipo_contratante", "fisica")


def montar_texto_contratante(dados):
    if tipo_contratante(dados) == "juridica":
        return f"""
        <b>{dados.get('razao_social', '')}</b>, pessoa jurídica de direito privado, inscrita no CNPJ:
        <b>{dados.get('cnpj', '')}</b>, com endereço na
        <b>{dados.get('endereco', '')}</b>, BAIRRO: <b>{dados.get('bairro', '')}</b>, CEP:
        <b>{dados.get('cep_contratante', '')}</b>, cidade: <b>{dados.get('cidade_contratante', '')}</b>,
        doravante denominada <b>CONTRATANTE</b>.
        """

    return f"""
    <b>{dados.get('nome_contratante', '')}</b>, pessoa física, brasileira, inscrita no CPF:
    <b>{dados.get('cpf', '')}</b>, RG: <b>{dados.get('rg', '')}</b>, com endereço na
    <b>{dados.get('endereco', '')}</b>, BAIRRO: <b>{dados.get('bairro', '')}</b>, CEP:
    <b>{dados.get('cep_contratante', '')}</b>, cidade: <b>{dados.get('cidade_contratante', '')}</b>,
    doravante denominado <b>CONTRATANTE</b>.
    """


def nome_assinatura_contratante(dados):
    if tipo_contratante(dados) == "juridica":
        return dados.get("razao_social", "")
    return dados.get("nome_contratante", "")


def desenhar_timbrado(canvas, doc):
    escrever_log(f"TIMBRADO_PATH = {TIMBRADO_PATH}")
    escrever_log(f"EXISTE = {os.path.exists(TIMBRADO_PATH)}")

    if os.path.exists(TIMBRADO_PATH):
        largura, altura = A4
        canvas.saveState()
        canvas.drawImage(
            TIMBRADO_PATH,
            0,
            0,
            width=largura,
            height=altura,
            preserveAspectRatio=False,
            mask="auto"
        )
        canvas.restoreState()
        escrever_log("TIMBRADO DESENHADO COM SUCESSO")
    else:
        escrever_log("TIMBRADO NÃO ENCONTRADO")

    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(A4[0] - 1.5 * cm, 1.0 * cm, f"Página {canvas.getPageNumber()}")
    canvas.restoreState()


def criar_documento(buffer):
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=5.2 * cm,
        bottomMargin=7.5 * cm,
        title="Contrato Rick e Bombom",
        author="Rick e Bombom Produções Artísticas"
    )

    largura_util = A4[0] - doc.leftMargin - doc.rightMargin
    altura_util = A4[1] - doc.topMargin - doc.bottomMargin

    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin,
        largura_util,
        altura_util,
        id="frame_contrato",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0
    )

    template = PageTemplate(
        id="contrato_template",
        frames=[frame],
        onPage=desenhar_timbrado
    )

    doc.addPageTemplates([template])
    return doc


def estilos_pdf():
    style_normal = ParagraphStyle(
        name="NormalCustom",
        fontName="Times-Roman",
        fontSize=11.2,
        leading=17,
        alignment=TA_JUSTIFY,
        spaceAfter=8,
    )

    style_titulo = ParagraphStyle(
        name="TituloCustom",
        parent=style_normal,
        fontName="Times-Bold",
        fontSize=11.8,
        leading=16,
        alignment=TA_CENTER,
        spaceAfter=10,
        spaceBefore=6
    )

    style_clausula = ParagraphStyle(
        name="ClausulaCustom",
        parent=style_normal,
        fontName="Times-Bold",
        fontSize=11.2,
        leading=16,
        alignment=TA_JUSTIFY,
        spaceAfter=4
    )

    style_assinatura = ParagraphStyle(
        name="AssinaturaCustom",
        parent=style_normal,
        fontName="Times-Roman",
        fontSize=11,
        leading=14,
        alignment=TA_CENTER,
        spaceAfter=4
    )

    style_centralizado = ParagraphStyle(
        name="CentralizadoCustom",
        parent=style_normal,
        alignment=TA_CENTER
    )

    return style_normal, style_titulo, style_clausula, style_assinatura, style_centralizado


def linha_assinatura(tamanho=42):
    return "_" * tamanho


def gerar_pdf(dados):
    buffer = BytesIO()
    doc = criar_documento(buffer)
    style_normal, style_titulo, style_clausula, style_assinatura, style_centralizado = estilos_pdf()

    formacao_texto = obter_formacao(dados.get("formacao", "acustico"))

    story = []

    intro = f"""
    <b>{EMPRESA['nome']}</b>, pessoa jurídica de direito privado, com razão social
    <b>{EMPRESA['nome_completo']}</b>, inscrita no CNPJ <b>{EMPRESA['cnpj']}</b>, com sede na
    <b>{EMPRESA['endereco']}</b>, CEP <b>{EMPRESA['cep']}</b>, <b>{EMPRESA['bairro']}</b> na cidade de
    <b>{EMPRESA['cidade']}</b>, doravante denominada <b>CONTRATADA</b>, de outro lado,
    {montar_texto_contratante(dados)} Resolvem firmar o presente contrato, que
    mutuamente aceitam e outorgam tendo entre si acertado, a prestação de serviço
    de show musical com os artistas <b>RICK &amp; BOMBOM</b> de conformidade com as
    cláusulas e condições que seguem:
    """
    story.append(Paragraph(intro, style_normal))
    story.append(Spacer(1, 0.2 * cm))

    story.append(Paragraph("CAPÍTULO I - DO OBJETO", style_titulo))

    story.append(Paragraph("Cláusula primeira -", style_clausula))
    clausula_1 = f"""
    A "<b>{EMPRESA['nome']}</b>" é uma empresa privada, com músicos capacitados,
    equipamentos técnicos apropriados e instrumentos musicais adequados, tem a
    função de promover, mediante remuneração por seus serviços, produção musical
    de shows. A (o) CONTRATANTE contrata os serviços daquela pelo correspondente
    aos seus interesses a <b>1 (um) show</b> com formação <b>{formacao_texto}</b>,
    para que neste período a empresa "<b>{EMPRESA['nome']}</b>" possa realizar um
    <b>SHOW MUSICAL</b>.
    """
    story.append(Paragraph(clausula_1, style_normal))

    story.append(Paragraph("Parágrafo primeiro -", style_clausula))
    story.append(Paragraph(
        "Constará de termo aditivo, a ser firmado pelas partes, eventual ampliação ou redução do show.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo segundo -", style_clausula))
    paragrafo_2 = f"""
    A CONTRATADA assume a responsabilidade do comparecimento às
    <b>{dados.get('hora_passagem', '11:00')}</b> para passagem de som no dia
    <b>{dados.get('data_evento', '')}</b> na <b>{dados.get('local_evento', '')}</b>, na cidade de
    <b>{dados.get('cidade_evento', '')}</b>, para <b>1 (um) show</b> dos cantores
    <b>RICK e BOMBOM</b>, com início às <b>{dados.get('hora_inicio', '13:00')}</b> horas
    o show do (a) CONTRATANTE.
    """
    story.append(Paragraph(paragrafo_2, style_normal))

    story.append(Paragraph("Parágrafo terceiro -", style_clausula))
    paragrafo_3 = f"""
    A apresentação, objeto deste contrato, terá o formato de 01 (hum) concerto
    musical (show) na respectiva data com duração total de
    {dados.get('duracao', '3 (três)')} horas. Depois de cumpridas as
    {dados.get('duracao', '3 (três)')} horas de show, a CONTRATADA está liberada e
    autorizada a retirar todos os equipamentos do local que lhe pertence. Os artistas
    e equipe estão sendo contratados exclusivamente para 01 (uma) apresentação no
    local e horário acima determinado, não assumindo nenhuma outra obrigação, em
    conjunto ou individualmente, de estar ou comparecer em qualquer outro local,
    participar de evento, ou ainda, de compromissos com qualquer interessado do (a)
    CONTRATANTE.
    """
    story.append(Paragraph(paragrafo_3, style_normal))

    story.append(Paragraph("Parágrafo quarto -", style_clausula))
    story.append(Paragraph(
        "O repertório musical a ser apresentado no dia do concerto musical (show) é escolhido e pré-estabelecido pela CONTRATADA, mediante reunião previamente definida para tratar da questão.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo quinto -", style_clausula))
    story.append(Paragraph(
        "No decorrer da preparação, a (o) CONTRATANTE, em tempo hábil, poderá dar sugestões sobre o repertório, mas sem vinculação de aceitação pela CONTRATADA.",
        style_normal
    ))

    story.append(Paragraph("CAPÍTULO II - OBRIGAÇÃO DA (O) CONTRATANTE", style_titulo))

    story.append(Paragraph("Cláusula segunda -", style_clausula))
    story.append(Paragraph("A (o) CONTRATANTE obriga-se a:", style_normal))

    obrigacoes_contratante = [
        "a) Disponibilizar uma mesa no estabelecimento, salão de festa e/ou igreja para os músicos e equipe, água e alimentação;",
        "b) Providenciar alvarás e licenças necessárias nas repartições públicas competentes, inclusive ECAD, bem como eventuais multas aplicadas pelo Poder Público mesmo depois da apresentação;",
        "c) Garantir a segurança dos equipamentos e instrumentos musicais, bem como todo e qualquer bem de propriedade da CONTRATADA durante a apresentação. Comprovado que os referidos danos ou prejuízos decorreram de mau funcionamento das instalações proporcionadas pela CONTRATANTE, ou de atos praticados por terceiros, a CONTRATADA fará os orçamentos de no mínimo 03 (três) serviços que deverão ser autorizados e pagos pela CONTRATANTE;",
        "d) Efetuar o pagamento integral à CONTRATADA, mesmo sem a apresentação do show por motivo de ausência de energia elétrica no local, ou, na ocorrência de qualquer fato que impedir ou atrapalhar a apresentação."
    ]
    for item in obrigacoes_contratante:
        story.append(Paragraph(item, style_normal))

    story.append(Paragraph("CAPÍTULO III - OBRIGAÇÃO DA CONTRATADA", style_titulo))

    story.append(Paragraph("Cláusula terceira -", style_clausula))
    story.append(Paragraph("A (o) CONTRATADA obriga-se a:", style_normal))

    obrigacoes_contratada = [
        "a) Comparecer pontualmente no local contratado, com uma antecedência mínima de 2 (duas) horas para que a CONTRATADA possa configurar o sistema de sonorização;",
        "b) Ser cordial e comprometida com a devida contratação, visando ao consequente resultado positivo das pretensões do (a) CONTRATANTE;",
        "c) Está sob responsabilidade da CONTRATANTE os equipamentos de áudio para uso exclusivo da mesma no evento."
    ]
    for item in obrigacoes_contratada:
        story.append(Paragraph(item, style_normal))

    story.append(Paragraph("CAPÍTULO IV - DO VALOR A SER PAGO E FORMA DE PAGAMENTO", style_titulo))

    story.append(Paragraph("Cláusula quarta -", style_clausula))
    clausula_4 = f"""
    O (a) CONTRATANTE pagará à CONTRATADA, pela execução dos serviços previstos
    neste contrato, a importância de <b>{formatar_valor(dados.get('valor', '1.400,00'))}</b>
    (<b>{dados.get('valor_extenso', 'mil e quatrocentos reais')}</b>), dividido em
    <b>{dados.get('parcelas', '10x (dez vezes)')}</b>, pagamentos feitos via
    <b>{dados.get('forma_pagamento', 'pix')}</b> à CONTRATADA.
    """
    story.append(Paragraph(clausula_4, style_normal))

    story.append(Paragraph("Parágrafo primeiro -", style_clausula))
    story.append(Paragraph(
        "Será cobrada multa de 6% (seis por cento), sem prejuízo da incidência de juros de 1% a.m. (um por cento ao mês) e correção monetária com base nos índices oficiais em caso de atraso.",
        style_normal
    ))


    story.append(Paragraph("Parágrafo segundo -", style_clausula))
    story.append(Paragraph(
        "O atraso no pagamento de qualquer uma das parcelas, caso o valor seja parcelado, facultará à CONTRATADA a rescisão deste contrato com a consequente suspensão da prestação de serviços contratados, independentemente de qualquer notificação ou interpelação, ficando ainda a CONTRATADA autorizada a cobrar judicialmente o valor das parcelas não pagas, devidamente corrigidas, acrescidas da multa contratual, despesas judiciais e honorários advocatícios do profissional a ser contratado para a cobrança, ficando também certo que poderá comunicar ao Serviço de Proteção ao Crédito o inadimplemento das obrigações pactuadas.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo terceiro -", style_clausula))
    story.append(Paragraph(
        "Na ocorrência de impossibilidade, por motivo de força maior, tais como temporal, vendaval e outros incidentes da natureza, na realização do show, as partes estudarão uma nova data para realização. Ficando a CONTRATANTE isenta do pagamento, depois de descontado o custo da equipe técnica, desde que este já tenha sido efetuado, e arcando novamente com as demais obrigações descritas na cláusula quarta.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo quarto -", style_clausula))
    story.append(Paragraph(
        "Caso ocorra interrupção do show por qualquer motivo alheio à vontade da CONTRATADA, após transcorridos 60 (sessenta) minutos do início, o mesmo será considerado realizado.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo quinto -", style_clausula))
    story.append(Paragraph(
        "Caso ocorra interrupção do show por qualquer motivo alheio à vontade da CONTRATADA, antes de transcorridos 60 (sessenta) minutos do seu início, a CONTRATADA permanecerá no local por até 1 (uma) hora para a devida solução do problema que gerou a interrupção. Persistindo o problema, a CONTRATADA deixará o local e o show será considerado realizado.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo sexto -", style_clausula))
    story.append(Paragraph(
        "Em caso de desistência antecipada do (a) CONTRATANTE, o mesmo se obriga a efetuar o pagamento da importância equivalente a 60% (sessenta por cento) do valor do cachê integral, ficando o valor pago como medida indenizatória.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo sétimo -", style_clausula))
    story.append(Paragraph(
        "É de inteira responsabilidade do (a) CONTRATANTE o recolhimento de todos os impostos e taxas oriundos do show aqui celebrado, sejam junto aos órgãos federais, estaduais e/ou municipais, a exemplo do Imposto Sobre Serviço (ISS), bem como a taxa de direitos autorais a ser recolhida junto ao ECAD, alvará junto aos órgãos públicos para realização de música ao vivo e licença junto à prefeitura da cidade para a perfeita realização do show. O local deve apresentar projeto acústico em perfeita ordem, sendo que, caso o show não se realize por negligência do (a) CONTRATANTE em algum desses motivos citados acima, o contratante arcará com o pagamento integral do valor combinado conforme cláusula quarta.",
        style_normal
    ))

    story.append(Paragraph("CAPÍTULO V - DA RESCISÃO", style_titulo))

    story.append(Paragraph("Cláusula quinta -", style_clausula))
    story.append(Paragraph(
        "O não cumprimento das cláusulas deste contrato, por qualquer das partes, determinará a sua rescisão imediata e automática, independentemente de notificação, sem prejuízo de responder por perdas e danos à parte inadimplente.",
        style_normal
    ))

    story.append(Paragraph("CAPÍTULO VII - DAS CONDIÇÕES GERAIS", style_titulo))

    story.append(Paragraph("Cláusula sexta -", style_clausula))
    story.append(Paragraph(
        "O não cumprimento das condições estipuladas neste contrato sujeita o (a) CONTRATANTE a arcar com os prejuízos que eventualmente possam afetar as atividades operacionais da CONTRATADA, os quais serão avaliados e, se for o caso, poderão ser devidamente compensados quando do pagamento dos serviços prestados.",
        style_normal
    ))

    story.append(Paragraph("Parágrafo primeiro -", style_clausula))
    story.append(Paragraph(
        "O (a) CONTRATANTE autoriza o uso de imagens do evento para divulgação em site, mostruários, portfólios e anúncios comerciais, respeitando-se a integridade e a moralidade do (a) CONTRATANTE.",
        style_normal
    ))

    story.append(Paragraph("CAPÍTULO VIII - DE ACORDO", style_titulo))

    story.append(Paragraph("Cláusula oitava -", style_clausula))
    story.append(Paragraph(
        "As partes elegem o foro da sede da CONTRATADA, localizada na cidade de Araçatuba, Estado de São Paulo, para solução de controvérsias ou litígios que, porventura, surgirem, renunciando a qualquer outro, por mais privilegiado que seja, sendo que a parte vencida deverá suportar as custas processuais e honorários advocatícios sucumbenciais.",
        style_normal
    ))

    story.append(Spacer(1, 0.7 * cm))
    story.append(Paragraph(
        "E, por estarem assim de comum acordo, as partes e os garantes assinam o presente instrumento em 2 (duas) vias, de idêntico teor, na presença das duas testemunhas abaixo subscritas, que a tudo presenciaram.",
        style_normal
    ))

    story.append(PageBreak())
    story.append(Spacer(1, 3.0 * cm))
    story.append(Paragraph(f"Penápolis/SP, {dados.get('data_assinatura', '23 de março de 2026')}.", style_normal))
    story.append(Spacer(1, 2.2 * cm))

    story.append(Paragraph(linha_assinatura(), style_assinatura))
    story.append(Paragraph(f"<b>{EMPRESA['nome']}</b>", style_assinatura))
    story.append(Spacer(1, 2.0 * cm))

    story.append(Paragraph(linha_assinatura(), style_assinatura))
    story.append(Paragraph(f"<b>{nome_assinatura_contratante(dados)}</b>", style_assinatura))
    story.append(Spacer(1, 2.0 * cm))

    story.append(Paragraph("Testemunha 1", style_assinatura))
    story.append(Paragraph("RG _____________________ / CPF _____________________", style_assinatura))
    story.append(Spacer(1, 1.6 * cm))

    story.append(Paragraph("Testemunha 2", style_assinatura))
    story.append(Paragraph("RG _____________________ / CPF _____________________", style_assinatura))

    doc.build(story)
    buffer.seek(0)
    return buffer


@app.route("/")
def index():
    return render_template("index.html", formacoes=FORMACOES)


@app.route("/gerar-pdf", methods=["POST"])
def gerar_pdf_route():
    try:
        dados = request.get_json()

        if dados.get("tipo_contratante") not in ("fisica", "juridica"):
            return jsonify({"erro": "Tipo de contratante inválido."}), 400

        campos_obrigatorios = [
            "tipo_contratante", "endereco", "bairro",
            "cep_contratante", "cidade_contratante", "data_evento",
            "local_evento", "cidade_evento", "valor", "formacao"
        ]

        if dados.get("tipo_contratante") == "juridica":
            campos_obrigatorios.extend(["razao_social", "cnpj"])
        else:
            campos_obrigatorios.extend(["nome_contratante", "cpf", "rg"])

        for campo in campos_obrigatorios:
            if not dados.get(campo):
                return jsonify({"erro": f"Campo obrigatório faltando: {campo}"}), 400

        if dados["formacao"] not in FORMACOES:
            return jsonify({"erro": "Formação inválida."}), 400

        pdf_buffer = gerar_pdf(dados)

        filename = f"contrato_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

        with open(filepath, "wb") as f:
            f.write(pdf_buffer.getvalue())

        pdf_buffer.seek(0)
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )

    except Exception as e:
        return jsonify({"erro": str(e)}), 500


if __name__ == "__main__":
    from waitress import serve
    serve(app, host="127.0.0.1", port=5000)
