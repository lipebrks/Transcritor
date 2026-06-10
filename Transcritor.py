import sys
import os 
import time
import threading 
import whisper
import warnings

#Impede avisos inuteis do python
warnings.filterwarnings("ignore")

transcricao_concluida = False
resultado_final = None

def obter_pasta_base():
    #Verifica se o código está rodando como um executavel ou como um arquivo py
    if getattr(sys, 'frozen', False):
        #Verifica onde o usuario clicou no executavel
        return os.path.dirname(sys.executable)
    #Verifica onde o arquivo py está localizado
    return os.path.dirname(os.path.abspath(__file__))    

pasta_base = obter_pasta_base()


caminho_ffmpeg = os.path.join(pasta_base, "ffmpeg")
#Adiciona temporariamente a pasta com o nome da variavel "caminho_ffmpeg" na lista de variaveis de ambiente do windows para que o programa possa rodar 
os.environ["PATH"] += os.pathsep + caminho_ffmpeg

def whisper_funcionamento(modelo, caminho_video):
    global transcricao_concluida, resultado_final

    try:
        #Inicia a transcrição do video com idioma travado para evitar que o whisper polua o terminal com essa informação
        resultado = modelo.transcribe(caminho_video, verbose = False, language = "pt", fp16 = False)

        resultado_final = resultado["text"]
        transcricao_concluida = True

    except Exception as e:
        print("\nErro ao transcrever, Verifique se o FFmpeg está devidamente instalado")
        print(f"Erro técnico: {e}")
        os._exit(1)

def iniciar_transcricao():
    global transcricao_concluida, resultado_final

    print("--- Transcritor de Vídeos ---")

    #Lista para ignorar formatos como PDF, fotos etc...
    formatos_permitidos = ['.mp4', '.mkv', '.mov']
    
    video_alvo = None
    caminho_txt_alvo = None

    arquivos_pasta = os.listdir(pasta_base)
    for arquivo in arquivos_pasta:
        nome_base, extensao = os.path.splitext(arquivo)

        if extensao.lower() in formatos_permitidos:
            #O "caminho_txt" não pode ser criado aleatoriamente na pasta em que o arquivo está, pois o executavel muitas vezes possui um caminho relativo que opera na memoria do computador
            caminho_txt = os.path.join(pasta_base, nome_base + ".txt")

            if not os.path.exists(caminho_txt):
                video_alvo = os.path.join(pasta_base, arquivo)
                caminho_txt_alvo = caminho_txt
                break

    if video_alvo is None:
        print("\nNão há nada para transcrever, por favor verifique se os arquivos foram adicionados a pasta correta.")
        
        input("\nPressione Enter para sair ...")
        sys.exit()

    #O basename vai retirar as informações inuteis e entregar apenas o nome do arquivo
    print(f"Arquivo recebido: {os.path.basename(video_alvo)}")

    print("Carregando IA de transcrição ...")
    
    try:
        modelo = whisper.load_model("small")
    except Exception as e:
        print("Falha ao carregar a IA de transcrição")
        input("\nPressione Enter para sair ...")
        sys.exit()

    print("Transcrevendo o vídeo ...")

    #Inicia uma thread secundaria para realizar a transcrição ao mesmo tempo em que realiza a contagem/monitoramento da barra de progresso, sem que uma tarefa interrompa a outra
    thread_ia = threading.Thread(target = whisper_funcionamento, args = (modelo, video_alvo))
    thread_ia.start()

    progresso = 0
    tempo = 1

    while progresso <= 100:
        if transcricao_concluida:
            progresso = 100
            print("\rProgresso: [100%] (Finalizando...)", end = "", flush = True)
            break

        print(f"\rProgresso: [{progresso : 02d} %]", end = "", flush = True)

        if progresso < 85:
            time.sleep(tempo)
            progresso += 1

        elif progresso < 99:
            tempo *= 1.1
            time.sleep(tempo)
            progresso += 1

        else:
            time.sleep(1)    

    thread_ia.join()
 
    try:
        with open(caminho_txt_alvo, "w", encoding="utf-8") as arquivo_bloco_notas:
            arquivo_bloco_notas.write(resultado_final.strip())

        print("\n--- Transcrição Concluída com Sucesso! ---")
        print(f"Seu arquivo de texto está salvo em: {caminho_txt_alvo}")
    except Exception as e:
        print(f"\nErro ao tentar salvar o arquivo de texto. Erro: {e}")

    input("\nPressione Enter para sair ...")

if __name__ == "__main__":
    iniciar_transcricao()