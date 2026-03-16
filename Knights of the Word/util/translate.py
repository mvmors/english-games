import streamlit as st
import json
import re
import time
import argostranslate.package
import argostranslate.translate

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
    except:
        pass
    return argostranslate.translate

def is_weird_word(original, translated):
    word = original.strip()
    if word.lower() == translated.strip().lower(): return True
    if not word.isalpha(): return True
    if len(word) < 2: return True
    return False

# --- INICIALIZAÇÃO DO ESTADO (SESSION STATE) ---
if 'res_en' not in st.session_state:
    st.session_state.res_en = None
if 'res_pt' not in st.session_state:
    st.session_state.res_pt = None
if 'processando' not in st.session_state:
    st.session_state.processando = False

# --- INTERFACE ---
st.set_page_config(layout="wide", page_title="Tradutor de Grande Escala")
st.title("🚀 Tradutor de Dicionário com Persistência")

translator = load_translator()

# Se já houver resultados, mostra opção de limpar para novo processamento
if st.session_state.res_en is not None:
    if st.button("🗑️ Limpar e Iniciar Novo"):
        st.session_state.res_en = None
        st.session_state.res_pt = None
        st.rerun()

input_text = st.text_area("Cole o JSON/Objeto aqui:", height=250)

# Só mostra o botão de iniciar se não houver resultado pronto
if st.session_state.res_en is None:
    if st.button("Iniciar Tradução"):
        if input_text:
            try:
                # 1. LIMPEZA E PARSE
                content = input_text.strip()
                content = re.sub(r'^\w+:\s*', '', content)
                content = re.sub(r'(\s|^)([a-zA-Z0-9_]+):', r'\1"\2":', content)
                content = re.sub(r',\s*\]', ']', content)
                content = re.sub(r',\s*\}', '}', content)
                data = json.loads(content)

                total_words = sum(len(words) for words in data.values())
                st.info(f"Total de palavras detectadas: {total_words}")

                progresso_bar = st.progress(0)
                status_texto = st.empty()
                
                filtered_en = {}
                translated_pt = {}
                palavras_processadas = 0
                start_time = time.time()

                # 2. LOOP DE PROCESSAMENTO
                for key, words in data.items():
                    clean_en = []
                    clean_pt = []
                    status_texto.markdown(f"### Processando Letra: **{key}**")
                    
                    for word in words:
                        try:
                            res = translator.translate(word, "en", "pt")
                            if not is_weird_word(word, res):
                                clean_en.append(word.upper())
                                clean_pt.append(res.upper())
                        except:
                            continue
                        
                        palavras_processadas += 1
                        if palavras_processadas % 20 == 0: # Atualiza UI menos vezes para performance
                            progresso_bar.progress(palavras_processadas / total_words)

                    filtered_en[key] = clean_en
                    translated_pt[key] = clean_pt

                # 3. SALVAR NO ESTADO
                st.session_state.res_en = json.dumps({"en": filtered_en}, indent=2, ensure_ascii=False)
                st.session_state.res_pt = json.dumps({"pt": translated_pt}, indent=2, ensure_ascii=False)
                
                st.success(f"Concluído em {time.time() - start_time:.1f} segundos!")
                st.rerun() # Força o rerun para mostrar os botões de download

            except Exception as e:
                st.error(f"Erro no processamento: {e}")
        else:
            st.warning("Insira o conteúdo para começar.")

# --- ÁREA DE DOWNLOAD (Fica fora do botão de processar) ---
if st.session_state.res_en and st.session_state.res_pt:
    st.divider()
    st.subheader("✅ Processamento Concluído! Baixe seus arquivos:")
    c1, c2 = st.columns(2)
    
    # Agora os botões não somem porque os dados estão salvos no session_state
    c1.download_button(
        label="💾 Baixar Inglês Filtrado (JSON)",
        data=st.session_state.res_en,
        file_name="en_clean.json",
        mime="application/json"
    )
    
    c2.download_button(
        label="💾 Baixar Português Traduzido (JSON)",
        data=st.session_state.res_pt,
        file_name="pt_final.json",
        mime="application/json"
    )