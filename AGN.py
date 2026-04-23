# Modified by Hilay Shah 2023-

import pandas as pd
import matplotlib.pylab as plt
from audiolazy import str2midi
from midiutil import MIDIFile
import numpy as np
import pickle
import csv


##############################################################################

path = '/Users/hilays79/RSAA/sonification/data/'
filename1 = 'TDE_AGN.lc'  #filename of csv with data

lc = pd.read_csv(path+filename1, delim_whitespace=True)
lc = lc[(lc['###MJD'] > 57900) & (lc['###MJD'] != 59199)].reset_index(drop=True)
time_axis = lc['###MJD']; time_axis = time_axis - min(time_axis)
flux = lc['median']
error = lc['duJy']

plt.figure()
plt.scatter(time_axis, flux)

#note set for mapping (or use a few octaves of a specific scale)
note_names = ['C2', 'C#2', 'E2', 'F#2', 'G2', 'G#2', 'B2',
             'C3', 'C#3', 'E3', 'F#3', 'G3', 'G#3', 'B3',
             'C4', 'C#4', 'E4', 'F#4', 'G4', 'G#4', 'B4',
             'C5', 'C#5', 'E5', 'F#5', 'G5', 'G#5', 'B5',
             'C6', 'C#6', 'E6', 'F#6', 'G6', 'G#6', 'B6',]

vel_min,vel_max = 35,127   #minimum and maximum note velocity

##############################################################################
def map_value(value,min_value,max_value,min_result,max_result):
    '''maps value (or array of values) from one range to another'''
    result = min_result + (value - min_value)/(max_value-min_value)*(max_result - min_result)
    return result
##############################################################################

## Compress Time
days_per_beat = 20
bpm = 60
duration_beats = ((max(time_axis)-min(time_axis))/days_per_beat+1)
t_data = map_value(time_axis, min(time_axis), max(time_axis), 0, duration_beats) #compress time from radius to beats, largest age (oldest crater) mapped to beat 0

## Calculate duration in seconds
duration_sec = max(t_data)*60/bpm #duration in seconds (actually, onset of last note)
print('Duration:',duration_sec,'seconds')

plt.figure()
plt.scatter(t_data, y_data)
plt.ylabel('flux')
plt.xlabel('time (s)')

## Normalize and scale y-axis data
y_data = map_value(flux, min(flux), max(flux), 0, 1) #normalize data, so it runs from 0 to 1 (makes scaling easier)
y_data = y_data

## Make list of MIDI numbers of chosen notes for mapping
note_midis = [str2midi(n) for n in note_names] #make a list of midi note numbers
n_notes = len(note_midis)
print('Resolution:',n_notes,'notes')

## Map y-axis data to MIDI notes and velocity
midi_data = []
vel_data = []
midi_data_low = []
t_data_low = []
for i in range(len(y_data)):
    note_index = round(map_value(y_data[i], 0, 1, 0, n_notes-1)) #bigger craters are mapped to lower notes
    midi_data.append(note_midis[note_index])

    if y_data[i]<0.3:  # if flux is low
        note_index = round(map_value(y_data[i], 0, 1, 0, n_notes-1)) #bigger craters are mapped to lower notes
        midi_data_low.append(note_midis[note_index])
        t_data_low.append(t_data[i])

    note_velocity = round(map_value(0.75, 0, 1, vel_min, vel_max)) #bigger craters will be louder
    vel_data.append(note_velocity)

## Save MIDI file
my_midi_file = MIDIFile(1) #one track
my_midi_file.addTempo(track=0, time=0, tempo=bpm)

my_midi_file_low = MIDIFile(2) #one track
my_midi_file_low.addTempo(track=1, time=0, tempo=bpm)

for i in range(len(y_data)):
    my_midi_file.addNote(track=0, channel=0, pitch=midi_data[i], time=t_data[i] , duration=1, volume=vel_data[i])

for i in range(len(midi_data_low)):
    my_midi_file_low.addNote(track=1, channel=0, pitch=midi_data_low[i], time=t_data_low[i] , duration=1, volume=vel_data[i])

with open(path + 'TDE.mid', "wb") as f:
    my_midi_file.writeFile(f)

with open(path + 'TDE_low.mid', "wb") as f:
    my_midi_file_low.writeFile(f)

print('Saved',path + '.mid')
