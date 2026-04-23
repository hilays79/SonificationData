# Modified by Hilay Shah 2023-

import pandas as pd
import matplotlib.pylab as plt
from audiolazy import str2midi
from midiutil import MIDIFile
import numpy as np
import pickle


##############################################################################

path = '/Users/hilays79/RSAA/sonification/data/'
filename = 'C:/Hilay_Lenovo_Transfer/sonification-tutorials/data/radius_props.txt'  #filename of csv with data
f = open(filename, "r")

df = pd.read_csv(filename, names=['radius','gzsolar','Babs','dens', 'mass', 'vol'], skiprows=1, sep='\s')

duration_beats = 52.8 #desired duration in beats (1 beat = 1 second if bpm=60)
bpm = 60 #tempo (beats per minute)

y_scale = 0.5  #scaling parameter for y-axis data (1 = linear)

#note set for mapping (or use a few octaves of a specific scale)
note_names = ['C2', 'D2', 'E2', 'F2', 'G2', 'A2', 'B2',
             'C3', 'D3', 'E3', 'F3', 'G3', 'A3', 'B3',
             'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
             'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 
             'C6', 'D6', 'E6', 'F6', 'G6', 'A6', 'B6']

vel_min,vel_max = 35,127   #minimum and maximum note velocity

##############################################################################
def map_value(value,min_value,max_value,min_result,max_result):
    '''maps value (or array of values) from one range to another'''
    result = min_result + (value - min_value)/(max_value-min_value)*(max_result - min_result)
    return result
##############################################################################

radius = df['radius'].values    #this is a numpy array (not a list), you can do mathematical operations directly on the object
gzsolar = df['gzsolar'].values
gzsolar = np.log(gzsolar)
Babs = df['Babs'].values  # volume parameter
vol_data = map_value(Babs, min(Babs), max(Babs), 0, 1)


## Compress Time
radius_per_beat = 2
bpm = 60
duration_beats = ((max(radius)-min(radius))/radius_per_beat+1)
t_data = map_value(radius, min(radius), max(radius), 0, duration_beats) #compress time from radius to beats, largest age (oldest crater) mapped to beat 0

## Calculate duration in seconds
duration_sec = max(t_data)*60/bpm #duration in seconds (actually, onset of last note)
print('Duration:',duration_sec,'seconds')

plt.figure()
plt.scatter(radius, Babs)
plt.ylabel('Babs')
plt.xlabel('radius (kpc)')

## Normalize and scale y-axis data
y_data = map_value(gzsolar, min(gzsolar), max(gzsolar), 0, 1) #normalize data, so it runs from 0 to 1 (makes scaling easier)
y_data = y_data

## Make list of MIDI numbers of chosen notes for mapping
note_midis = [str2midi(n) for n in note_names] #make a list of midi note numbers
n_notes = len(note_midis)
print('Resolution:',n_notes,'notes')

## Map y-axis data to MIDI notes and velocity
midi_data = []
vel_data = []
for i in range(len(y_data)):
    note_index = round(map_value(y_data[i], 0, 1, 0, n_notes-1)) #bigger craters are mapped to lower notes
    midi_data.append(note_midis[note_index])

    note_velocity = round(map_value(vol_data[i], 0, 1, vel_min, vel_max)) #bigger craters will be louder
    vel_data.append(note_velocity)

## Save MIDI file
my_midi_file = MIDIFile(1) #one track
my_midi_file.addTempo(track=0, time=0, tempo=bpm)

for i in range(len(y_data)):
    my_midi_file.addNote(track=0, channel=0, pitch=midi_data[i], time=t_data[i] , duration=1, volume=vel_data[i])

with open(path + 'gzBabs.mid', "wb") as f:
    my_midi_file.writeFile(f)
print('Saved',path + '.mid')
