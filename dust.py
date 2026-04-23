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
filename1 = 'tomusic_background.csv'  #filename of csv with data
filename2 = 'tomusic_mydata.csv'  #filename of csv with data

df1 = pd.read_csv(path+filename1)
df2 = pd.read_csv(path+filename2)

plt.figure()
plt.scatter(df1['x_metallicity'].values, df1['y_log_dgr'].values)
# make x limit of this plot from 7 to 9
plt.xlim(7,9)
plt.ylim(-10, -1)

remove_ind = np.where(df1['x_metallicity'].values<-10)[0]
df1 = df1.drop(remove_ind)
df1 = df1.reset_index(drop=True)
remove_ind1 = np.where(df1['y_log_dgr'].values<-10)[0]
df1 = df1.drop(remove_ind1)
df1 = df1.reset_index(drop=True)

plt.figure()
plt.scatter(df2['x_metallicity'].values, df2['y_log_dgr'].values)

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
df1_gz = df1['x_metallicity'].values
df1_dgr = df1['y_log_dgr'].values
df2_dgr = df2['y_log_dgr'].values

## Compress Time
gz_per_beat = 0.024
bpm = 60
duration_beats = ((max(df1_gz)-min(df1_gz))/gz_per_beat+1)
t_data = map_value(df1_gz, min(df1_gz), max(df1_gz), 0, duration_beats) #compress time from radius to beats, largest age (oldest crater) mapped to beat 0
t_data2 = map_value(df2['x_metallicity'].values, min(df1['x_metallicity'].values), max(df1['x_metallicity'].values), 0, duration_beats) #compress time from radius to beats, largest age (oldest crater) mapped to beat 0

## Calculate duration in seconds
duration_sec = max(t_data)*60/bpm #duration in seconds (actually, onset of last note)
print('Duration:',duration_sec,'seconds')

## Normalize and scale y-axis data
y_data = map_value(df1_dgr, min(df1_dgr), max(df1_dgr), 0, 1) #normalize data, so it runs from 0 to 1 (makes scaling easier)
y_data2 = map_value(df2_dgr, min(df1_dgr), max(df1_dgr), 0, 1) #normalize data, so it runs from 0 to 1 (makes scaling easier

plt.figure()
plt.scatter(t_data, y_data, label='data1')
plt.scatter(t_data2, y_data2, label='data2')
plt.ylabel('dgr')
plt.xlabel('time')
plt.legend()

## Make list of MIDI numbers of chosen notes for mapping
note_midis = [str2midi(n) for n in note_names] #make a list of midi note numbers
n_notes = len(note_midis)
print('Resolution:',n_notes,'notes')

## Map y-axis data to MIDI notes and velocity
midi_data = []
vel_data = []
midi_data2 = []
for i in range(len(y_data)):
    note_index = round(map_value(y_data[i], 0, 1, 0, n_notes-1)) #bigger craters are mapped to lower notes
    midi_data.append(note_midis[note_index])

    note_velocity = round(map_value(0.75, 0, 1, vel_min, vel_max)) #bigger craters will be louder
    vel_data.append(note_velocity)

for i in range(len(y_data2)):
    note_index2 = round(map_value(y_data2[i], 0, 1, 0, n_notes-1)) #bigger craters are mapped to lower notes
    midi_data2.append(note_midis[note_index2])

plt.figure()
plt.scatter(t_data, midi_data, label='data1')
plt.scatter(t_data2, midi_data2, label='data2')
plt.ylabel('MIDI note number')
plt.xlabel('time')
plt.legend()

## Save MIDI file
my_midi_file = MIDIFile(1) #one track
my_midi_file2 = MIDIFile(2) # track
my_midi_file.addTempo(track=0, time=0, tempo=bpm)
my_midi_file2.addTempo(track=1, time=0, tempo=bpm)

for i in range(len(y_data)):
    my_midi_file.addNote(track=0, channel=0, pitch=midi_data[i], time=t_data[i] , duration=1, volume=vel_data[i])

for i in range(len(y_data2)):
    my_midi_file2.addNote(track=1, channel=0, pitch=midi_data2[i], time=t_data2[i] , duration=1, volume=vel_data[i])

with open(path + 'dust_bg.mid', "wb") as f:
    my_midi_file.writeFile(f)

with open(path + 'dust_fg.mid', "wb") as f:
    my_midi_file2.writeFile(f)

print('Saved',path + '.mid')
