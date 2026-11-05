import heapq

import cv2
import numpy as np
import sympy
from scipy import ndimage

#import function
#from  function import *

def bright_channel(i):
    M, N, _ = i.shape #dimensione dell'immagine

    #quello degli zeri sul vettore con il valore di i (riempimento senza aggiungere informazioni)
    padded = np.pad(i,((int(w/2), int(w/2)), (int(w/2), int(w/2)), (0,0)),'edge') #NB

    #creazione del vettore dark channel
    bright = np.zeros((M,N))

    #selezione dell'intensità più bassa dei pixel tra i tre canali
    for i,j in np.ndindex(bright.shape):
        bright[i,j] = np.max(padded[i:i + w, j:j + w, :]) 
    return bright

def channel_intensities(image):

    #leggo i 3 canali dell'immagine
    b,g,r = cv2.split(image)
    
    #calcolo l'intensità media di ogni canale
    t=image.size / 3
    bx = float(np.sum(b)) / t
    gx = float(np.sum(g)) / t
    rx = float(np.sum(r)) / t
    
    #idenfitico gli indici delle intensità massime, medie e minime dei canali
    var={bx:bi,gx:gi,rx:ri}
    cmax=var.get(max(var))
    cmin=var.get(min(var))
    if ((cmax==1 or cmax==2) and (cmin==1 or cmin==2)):
        cmid=0
    if((cmax==0 or cmax==2) and (cmin==0 or cmin==2)):
        cmid=1
    if((cmax==0 or cmax==1) and (cmin==0 or cmin==1)):
        cmid=2
    return cmax,cmid,cmin, bx,gx,rx,b,g,r



def bgsubr(i,bright):
    M, N = bright.shape #dimensione dell'immagine

    #prende l'indice del massimo, medio e minimo canale colore
    cmax, cmid, cmin, _,_,_,_,_,_ = channel_intensities(image)

    #creazione del vettore maximum color difference
    bgsubr = np.zeros((M,N))

    #separazione nei 3 vettori canali colore
    arrcmax = i[...,cmax]
    arrcmid = i[...,cmid]
    arrcmin = i[...,cmin]

    #calcola la massima differenza di canale per ogni pixel
    for mi in range(M):
        for ni in range(N):
            bgsubr[mi][ni] = 1 - max(max(arrcmax[mi][ni]-arrcmin[mi][ni], 0), max(arrcmid[mi][ni],0))
    return bgsubr


 
def rectify_bright(bgsubr):
    # Calcolo della saturazione del canale dell'immagine
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)

    #Calcolo del coefficiente lambda
    lambd = (hsv[...,1].max())/255

    #Calcolo della luce di canale rettificata
    ibright = (bright*lambd)+(bgsubr*(1-lambd))
    return ibright
    
											  
											  
def atmospheric_light(i, bright):
    M, N = ibright.shape
    at = np.empty(3)
    selectvar = []

    #Memorizzare un array 3d in un array 2d

    flati = i.reshape(M*N, 3)

    # Estrazione dell immagine filtro grigio

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = np.float64(gray)/255

    #Produrre la varianza in un blocco per ogni pixel dall immagine grigia

    win_var = ndimage.generic_filter(gray, np.var, size = 3) ##funzione aggiornata da "nd" a "ndimage"(?)
    minvar=256

    #Trovare i migliori pixel scuri 

    flatbright = ibright.ravel()
    top = heapq.nsmallest(int(M*N*0.1),flatbright)

    #Trovare il pixel scuro con la minima varianza di intensità

    a = np.where(np.isin(ibright, top))
    for n in range(0, len(a[0])):
        (b,c) = (a[0][n], a[1][n])
        selectvar.append(win_var [b,c])
        if (minvar>np.amin(selectvar)):
            minvar = np.amin(selectvar)
            ib, ic = b,c
            if(minvar == 0) : break
    #Prendo l'intensità della luce atmosferica
    at[0] = i[ib,ic,0]
    at[1] = i[ib,ic,1]
    at[2] = i[ib,ic,2]
    return at
    
    
											  
											  
											  
def initial_transmission(a, ibright):

	M, N = ibright.shape # Dimensione dell'array dell'immagine
	init = np.zeros((M,N)) # Transimittanza iniziale
	
	# Calcolo della transmittanza su ogni canale
	for i in range(3):
		init = init + ((ibright-a[i])/(1.-a[i]))
		init = (init - np.min(init))/(np.max(init) - np.min(init))
	init = init/3
	
	# Calcolo del valore medio della transmittanza
	return (init - np.min(init))/(np.max(init) - np.min(init))

def refined_transmission(init):
    refined = np.full_like(init,0)



    #estraggo il gray filter image
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    #gray = np.float64(gray)/255
    #init = np.float64(init)/255
    init = np.float32(init)
    gray = np.float32(gray)/255

    refined = cv2.ximgproc.guidedFilter(gray, init, 100, 10)
    #refined = cv2.GaussianBlur(gray, (3,3),0)
    #cv2.ximgproc.guidedFilter(gray, init, refined, radius=30, eps=1)
    return refined


											  
def restoration_image(i,a,refined):
    M,N, _ = i.shape

    #broadcasting the refined transmission into a 3D array
    corrected = np.broadcast_to(refined[:,:,None], (refined.shape[0], refined.shape[1],3))

    #restoring the original image
    j=((i-a)/corrected)+a
    return j


def histogram_equalization(j):
	M, N, _ = j.shape # Dimensione dell'immagine restaurata
	
	# Creazione della media dei colori di canale
	bluemean, greenmean, redmean = float("%0.5f" % (2)), float("%0.5f" % (2)), float("%0.5f" % (2))

	# Mantenimento nel caso di pixel negativi
	for mi in range(M):
		for ni in range(N):
			if (j[mi,ni,0] <= 0):
				j[mi,ni,0] = 0
			if (j[mi,ni,1] <= 0):
				j[mi,ni,1] = 0
			if (j[mi,ni,2] <= 0):
				j[mi,ni,2] = 0

	# Prendo la media e l'array di ogni canale
	_,_,_, b, g, r, barr, garr, rarr = channel_intensities(j*255)

	# Normalizzazione dell'intensità in [0, 1]
	barr = barr/255
	garr = garr/255
	rarr = rarr/255

	# Assegnazione della media ricercata per ogni canale
	bidx = 0.4
	gidx = 0.3
	ridx = 0.1
	
	# Equalizzazione del canale blu
	if (bidx>0):
		bint = np.float64("%0.5f" % (bidx))
		while (bluemean<bint-0.03 or bluemean>bint+0.03): #and bluemean<0.99:
			bluemean = np.float64("%0.5f" % (float((np.sum(barr)))/(M*N)))
			print(bint, bluemean)
			powb = np.log(bint)/np.log(bluemean)
			barr = (barr)**(powb)

	# Equalizzazione del canale verde
	if (gidx>0):
		gint = np.float64("%0.5f" % (gidx))
		while (greenmean<gint-0.03 or greenmean>gint+0.03): #and greenmean<0.99:
			greenmean = np.float64("%0.5f" % (float((np.sum(garr)))/(M*N)))
			print(gint, greenmean)
			powg = np.log(gint)/np.log(greenmean)
			garr = (garr)**(powg)

	# Equalizzazione del canale rosso
	if (ridx>0):
		rint = np.float64("%0.5f" % (ridx))
		while (redmean<rint-0.03 or redmean>rint+0.03): #and redmean<0.99:
			redmean = np.float64("%0.5f" % (float((np.sum(rarr)))/(M*N)))
			print(rint, redmean)
			powr = np.log(rint)/np.log(redmean)
			rarr = (rarr)**(powr)

	# Unione dei tre canali nella nuova immagine restaurata
	for mi in range(M):
		for ni in range(N):
			j[mi, ni, 0] = barr[mi, ni]
			j[mi, ni, 1] = garr[mi, ni]
			j[mi, ni, 2] = rarr[mi, ni]
	return j




if __name__ == "__main__":


    global w,bi,gi,ri, folder, source, image
    w= 15
    bi,gi,ri = 0,1,2
    #Leggere immagine
    print('Reading Image...')
    folder = "C:/Users/matti/Desktop/"
    source = "IMG_1620_input.jpg"
    image = cv2.imread(folder + source)
    #cv2.imshow("image", image)

    #Conversione immagine in vettore numerico con 3 canali
    i=np.asarray(image, dtype=np.float64)
    i=i[:, :, :3]/255

    #Stampare le dimensioni dell immagine
    height, width, _ = i.shape
    print ('Image dimaensions: (Height:', height, 'Width:', width, ')')
    if(height >600) and (width >600):
        print('Your source image is lange. The program might risk running for a long time.')
    print('\n')

    #Scrivere l'immagine di input
    #cv2.imwrite(folder + 'original_image.jpeg',image)

    #Prendere il canale luminoso
    print('Processing bright channel...')
    bright=bright_channel(i)
    #cv2.imwrite(folder + 'bright_channel.jpeg', bright*255)
    print('Bright channel saved successfully')
    print('\n')

    #Prendere il canale luminoso

    print('Processing the bright channel rectification...')
    bgsubr = bgsubr(i, bright)
    ibright = rectify_bright(bgsubr)
    #cv2.imwrite(folder + 'rectified_bright.jpeg', ibright*255)
    print('Rectified bright channel saved successfully')
    print('\n')

    #prendo la luce atmosferica
    print("Processando la luce atmosferica...")
    a=atmospheric_light(i,ibright)
    print("\Atmospheric light: {}".format(a))
    print("\n")

    #prendo la initial transmission
    print("Processando la initial transmission...")
    init= initial_transmission(a, ibright)
    white = np.full_like(bright,255)
    #cv2.imwrite(folder + "initial_transmission.jpeg", init*white)
    print(init)
    print(init.shape)
    print(init[1][1])
    print("Initial transmission salvata")
    print("\n")

    #prendo la refined transmission
    print("Processando la refined transmission...")
    refined = refined_transmission(init)
    #cv2.imwrite(folder + "transmission_corrected.jpeg", refined*white)
    print("Refined transmission salvata")
    print("\n")

    #prendo l'immagine restorata
    print("Processando la restorazione dell'immagine...")
    j= restoration_image(i,a, refined)
    #cv2.imwrite(folder + "restoration_image.jpeg", j*255)
    print("Restored image salvata")
    print("\n")

    #getting histogram equalization
    print("Processing histogram equalization...")
    result = histogram_equalization(j)
    cv2.imwrite(folder + "final_result.jpeg",result*255)
    print("Risultati finali salvati con successo")
    print("\n")
