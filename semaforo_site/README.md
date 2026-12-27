# Semáforo FODMAP

Site em Python (Flask) para estudo da dieta low FODMAP: 433 alimentos, cardápio de 7 dias,
lista de compras, leitor de rótulo, fases, diário de sintomas. Funciona no celular e no computador.

## Rodar no seu computador

Precisa do Python 3.10 ou mais novo.

    pip install -r requirements.txt
    python app.py

Abra http://127.0.0.1:5000. Para testar: `python testes.py`.
(No Windows, o `gunicorn` é instalado mas não roda; no computador use `python app.py`.)

## Publicar de graça e ganhar um link HTTPS (Render)

1. Crie uma conta em https://github.com e um repositório novo, por exemplo `semaforo-fodmap`.
2. Na página do repositório, clique em **uploading an existing file** e arraste
   **o conteúdo** desta pasta (os arquivos e as pastas `dados`, `static`, `templates`).
   O `app.py` precisa ficar na raiz. Clique em **Commit changes**.
3. Crie uma conta em https://render.com entrando com o GitHub.
4. Clique em **New > Web Service** e escolha o repositório.
5. Preencha:
   - Language: `Python 3`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
   - Instance Type: **Free**
6. Crie o serviço e espere terminar. O link aparece no topo, no formato
   `https://nome-do-servico.onrender.com`. Ele já vem com HTTPS e pode ser compartilhado.

Alternativa ao passo 4: **New > Blueprint**, que lê o arquivo `render.yaml` e preenche tudo.

Depois, cada arquivo alterado no GitHub atualiza o site sozinho.

### Limites do plano grátis

- Depois de 15 minutos sem visitas o site "dorme". A próxima visita demora cerca de 1 minuto.
  Antes de uma apresentação, abra o link alguns minutos antes.
- São 750 horas por mês por conta.
- Fonte: https://render.com/docs/free (confira, pois as regras podem mudar).

## Arquivos

| Arquivo | Função |
|---|---|
| `app.py` | Rotas do site e da API |
| `validacao.py` | Confere o que chega do navegador |
| `regras.py` | Restrições de saúde, bloqueios, metas, testes e rótulo |
| `cardapio.py` | Montagem do cardápio |
| `dados/*.csv` | Alimentos e ingredientes (abre no Excel, separador `;`) |
| `templates/` | Páginas HTML |
| `static/` | CSS, JavaScript e ícone |
| `testes.py` | Testes automáticos |

Para estudar: `app.py`, `regras.py`, `cardapio.py`, `static/js/comum.js`.

## Como mudar um alimento (`dados/alimentos.csv`)

- `nivel`: V liberado, A porção pequena, R evitar, N sem teste
- `grupos`: F frutanos, G GOS, L lactose, U frutose, S sorbitol/poliol, M manitol
- `marcas`: G glúten, W trigo, D leite, E ovo, P peixe, C frutos do mar, A amendoim, N castanhas,
  S soja, Z gergelim, h sódio, q açúcar, t gordura, r refluxo, w álcool, m carne, o outro de origem animal

As marcas controlam o que é escondido por alergia. Confira bem e rode `python testes.py`.

## Privacidade

Não há banco de dados nem login. Perfil e diário ficam no navegador de cada pessoa. Para calcular,
o navegador envia o perfil ao servidor, que não o grava. Cada visitante vê só os próprios dados.

## Limites do conteúdo

Cores e porções são aproximadas. Parte vem de materiais públicos da Universidade Monash e listas
derivadas; os 433 itens não foram conferidos um a um, e pratos, produtos prontos e vários alimentos
brasileiros são estimativas. Nenhum nutricionista revisou. A low FODMAP é para SII diagnosticada,
por pouco tempo, seguida de reintrodução.
