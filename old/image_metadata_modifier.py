import cv2
from exif import Image
import os

####DEFINIZIONE DEI PATH UTILI####
_folder_sx_cam = r"C:\Users\andre\OneDrive\Desktop\foto_sx_cam"
_folder_dx_cam = r"C:\Users\andre\OneDrive\Desktop\foto_dx_cam"
_image_name_sx = r"\photo_test_sx_"
_image_name_dx = r"\photo_test_dx_"

####CHECK ESISTENZA CARTELLA PER IL SALVATAGGIO DELLE FOTO IN JPG CON PROFONDITA'####
if(os.path.exists(_folder_sx_cam + r"\foto_jpeg_sx")!=True):
    os.mkdir(_folder_sx_cam + r"\foto_jpeg_sx")
    print("Cartella foto_jpeg_sx creata")
else:
    print("Cartella foto_jpeg_sx già esistente")

if(os.path.exists(_folder_dx_cam + r"\foto_jpeg_dx")!=True):
    os.mkdir(_folder_dx_cam + r"\foto_jpeg_dx")
    print("Cartella foto_jpeg_dx creata")
else:
    print("Cartella foto_jpeg_dx già esistente")


print("\nConversione delle immagini provenienti dalla camera sx:")
####CONVERSIONE IMMAGINI DA PNG A JPEG (IMMAGINI DELLA CAMERA DI SINISTRA)####
for sx_index in range(len(os.listdir(os.path.join(_folder_sx_cam)))-2):
    image_name_sx = os.path.join(_folder_sx_cam + _image_name_sx + str(sx_index+1))
    image_name_sx_jpeg = os.path.join(_folder_sx_cam + r"\foto_jpeg_sx" + _image_name_sx + str(sx_index+1))

    #Apertura immagine i-esima
    image = cv2.imread(image_name_sx + ".png")
    # Salvataggio immagine di input in formato jpeg
    cv2.imwrite(image_name_sx_jpeg + ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 100])

print("Fatto!\n")
####AGGIUNTA DELLA PROFONDITA' (IMMAGINI DELLA CAMERA DI SINISTRA)####
# Apertura file txt per ricavare il numero di righe contenute nel file txt
f_sx = open(_folder_sx_cam + r"\depth_sx.txt", "r")
len_file_txt_sx = len(f_sx.readlines())
f_sx.close()

print("Aggiornamento dei metadati delle immagini provenienti dalla camera sx:")
# Apertura file txt per la lettura della profondità
f_sx = open(_folder_sx_cam + r"\depth_sx.txt", "r")

#Loop che aggiunge la profondità nelle proprietà delle immagini
for i in range(len_file_txt_sx):
    # Lettura riga nel file txt in cui ad ogni nome è associata la profondità
    label = f_sx.readline() # Con il file aperto, la funzione readline(), richiamata ciclicamente, passa alla riga
                            # successiva automaticamente
    #Split della linea letta
    label_arr = label.split(" ") # label_arr è un array di due elementi. Nella posizione 0 c'è il nome
                                # dell'immagine, nella posizione 1 c'è la profondità

    #Apertura dell'immagine i-esima per l'aggiunta della profondità
    with open(os.path.join(_folder_sx_cam + r"\foto_jpeg_sx" + "\\" + label_arr[0]) + ".jpg", 'rb') as img_file:
        img = Image(img_file)
        # Aggiunta della profondità nel campo "commento" delle proprietà della foto
        img.user_comment = str("Acquisition depth: "+ label_arr[1]+ "m")

    # Check updated metadata
    # print(f'Comment: {img.get("user_comment")}')

    # Salvataggio dell'immagine con i metadata aggiornati
    with open(os.path.join(_folder_sx_cam + r"\foto_jpeg_sx" + "\\" + label_arr[0]) + ".jpg", 'wb') as new_image_file:
        new_image_file.write(img.get_file())
print("Fatto!\n")
# Chiusura del file txt
f_sx.close()

################################################################################################

print("Conversione delle immagini provenienti dalla camera dx:")
####CONVERSIONE IMMAGINI DA PNG A JPEG (IMMAGINI DELLA CAMERA DI DESTRA)####
for dx_index in range(len(os.listdir(os.path.join(_folder_dx_cam)))-2):
    image_name_dx = os.path.join(_folder_dx_cam + _image_name_dx + str(dx_index+1))
    image_name_dx_jpeg = os.path.join(_folder_dx_cam + r"\foto_jpeg_dx" + _image_name_dx + str(dx_index+1))

    #Apertura immagine i-esima
    image = cv2.imread(image_name_dx + ".png")
    # Salvataggio immagine di input in formato jpeg
    cv2.imwrite(image_name_dx_jpeg + ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 100])

print("Fatto!\n")
####AGGIUNTA DELLA PROFONDITA' (IMMAGINI DELLA CAMERA DI DESTRA)####
# Apertura file txt per ricavare il numero di righe contenute nel file txt
f_dx = open(_folder_dx_cam + r"\depth_dx.txt", "r")
len_file_txt_dx = len(f_dx.readlines())
f_dx.close()

print("Aggiornamento dei metadati delle immagini provenienti dalla camera dx:")
# Apertura file txt per la lettura della profondità
f_dx = open(_folder_dx_cam + r"\depth_dx.txt", "r")

#Loop che aggiunge la profondità nelle proprietà delle immagini
for i in range(len_file_txt_dx):
    # Lettura riga nel file txt in cui ad ogni nome è associata la profondità
    label_dx = f_dx.readline() # Con il file aperto, la funzione readline(), richiamata ciclicamente, passa alla riga
                                # successiva automaticamente
    #Split della linea letta
    label_arr_dx = label_dx.split(" ") # label_arr è un array di due elementi. Nella posizione 0 c'è il nome
                                        # dell'immagine, nella posizione 1 c'è la profondità

    #Apertura dell'immagine i-esima per l'aggiunta della profondità
    with open(os.path.join(_folder_dx_cam + r"\foto_jpeg_dx" + "\\" + label_arr_dx[0]) + ".jpg", 'rb') as img_file:
        img = Image(img_file)
        # Aggiunta della profondità nel campo "commento" delle proprietà della foto
        img.user_comment = str("Acquisition depth: " + label_arr_dx[1] + "m")


    # Salvataggio dell'immagine con i metadata aggiornati
    with open(os.path.join(_folder_dx_cam + r"\foto_jpeg_dx" + "\\" + label_arr_dx[0]) + ".jpg", 'wb') as new_image_file:
        new_image_file.write(img.get_file())
print("Fatto!\n")
# Chiusura del file txt
f_dx.close()

print("Processo completato con successo.")
################################################################################################



