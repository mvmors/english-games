import streamlit as st
import json
import re
import time
import logging
import traceback
import argostranslate.package
import argostranslate.translate

# --- CONFIGURAÇÃO DE LOGS NO TERMINAL ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# --- CONFIGURAÇÃO DO TRADUTOR ---
@st.cache_resource
def load_translator():
    from_code = "en"
    to_code = "pt"
    try:
        argostranslate.package.update_package_index()
        available_packages = argostranslate.package.get_available_packages()
        package_to_install = next(
            filter(lambda x: x.from_code == from_code and x.to_code == to_code, available_packages)
        )
        argostranslate.package.install_from_path(package_to_install.download())
        logger.info("Modelo de tradução carregado com sucesso.")
    except Exception as e:
        logger.error(f"Erro ao carregar tradutor: {e}")
    return argostranslate.translate

def is_weird_word(original, translated):
    word = original.strip()
    if word.lower() == translated.strip().lower(): return True
    if not word.isalpha(): return True
    if len(word) < 2: return True
    return False

# --- UI E ESTADO ---
st.set_page_config(layout="wide", page_title="Debug Translator")
st.title("Leitor Serial - MICROSENS ASM")

if 'res_en' not in st.session_state: st.session_state.res_en = None
if 'res_pt' not in st.session_state: st.session_state.res_pt = None

translator = load_translator()

input_text = st.text_area("Cole o JSON/Objeto aqui:", height=250)

if st.button("Iniciar Tradução"):
    logger.info("Botão 'Iniciar Tradução' clicado.")
    
    if input_text:
        try:
            start_time = time.time()
            
            # 1. PRÉ-PROCESSAMENTO
            logger.info("Iniciando limpeza de texto via Regex...")
            content = input_text.strip()
            content = re.sub(r'^\w+:\s*', '', content)
            content = re.sub(r'(\s|^)([a-zA-Z0-9_]+):', r'\1"\2":', content)
            content = re.sub(r',\s*\]', ']', content)
            content = re.sub(r',\s*\}', '}', content)
            
            logger.info("Tentando realizar o parse do JSON...")
            data = json.loads(content)
            logger.info(f"JSON carregado. Chaves encontradas: {list(data.keys())}")

            total_words = sum(len(words) for words in data.values())
            logger.info(f"Total de palavras para processar: {total_words}")
            
            st.info(f"Processando {total_words} palavras...")
            progresso_bar = st.progress(0)
            status_texto = st.empty()
            
            filtered_en = {}
            translated_pt = {}
            palavras_processadas = 0

            # 2. LOOP DE TRADUÇÃO
            for key, words in data.items():
                logger.info(f"Processando letra/chave: {key} ({len(words)} palavras)")
                clean_en = []
                clean_pt = []
                
                for word in words:
                    try:
                        res = translator.translate(word, "en", "pt")
                        if not is_weird_word(word, res):
                            clean_en.append(word.upper())
                            clean_pt.append(res.upper())
                    except Exception as e:
                        logger.warning(f"Falha na palavra '{word}': {e}")
                        continue
                    
                    palavras_processadas += 1
                    if palavras_processadas % 50 == 0:
                        progresso_bar.progress(palavras_processadas / total_words)
                
                filtered_en[key] = clean_en
                translated_pt[key] = clean_pt

            # 3. FINALIZAÇÃO
            st.session_state.res_en = json.dumps({"en": filtered_en}, indent=2, ensure_ascii=False)
            st.session_state.res_pt = json.dumps({"pt": translated_pt}, indent=2, ensure_ascii=False)
            
            logger.info(f"Processamento concluído em {time.time() - start_time:.2f}s")
            st.success("Concluído!")
            st.rerun()

        except json.JSONDecodeError as e:
            logger.error(f"ERRO DE JSON: {e}")
            st.error(f"Erro no formato do JSON. Verifique o terminal para detalhes.")
        except Exception as e:
            logger.error("OCORREU UM ERRO NÃO ESPERADO:")
            logger.error(traceback.format_exc()) # Imprime o erro completo no terminal
            st.error(f"Erro crítico: {e}")
    else:
        st.warning("O campo de texto está vazio.")

# --- ÁREA DE DOWNLOAD ---
if st.session_state.res_en:
    st.divider()
    c1, c2 = st.columns(2)
    c1.download_button("💾 Baixar EN", st.session_state.res_en, "en_clean.json")
    c2.download_button("💾 Baixar PT", st.session_state.res_pt, "pt_final.json")