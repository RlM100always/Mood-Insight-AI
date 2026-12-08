import React,{useState} from 'react';
import {Alert,Text,TextInput} from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import * as FileSystem from 'expo-file-system/legacy';
import * as Sharing from 'expo-sharing';
import * as Crypto from 'expo-crypto';
import {encryptBackup,decryptBackup} from '../backup';
import {createBackupSnapshot,mergeBackupSnapshot} from '../data/vault';
import {Panel,Action,st,colors} from './Shared';
type Props={refresh:()=>Promise<void>};
export function BackupRestore({refresh}:Props){
 const [passphrase,setPassphrase]=useState(''),[confirm,setConfirm]=useState(''),[busy,setBusy]=useState(false),[status,setStatus]=useState(''),[backupUri,setBackupUri]=useState<string|null>(null);
 const exportNow=async()=>{
  if(busy)return;
  if(passphrase.length<12){Alert.alert('Passphrase too short','Use at least 12 characters. Keep it safe; a lost passphrase cannot be recovered.');return;}
  if(passphrase!==confirm){Alert.alert('Passphrases do not match','Enter the same passphrase twice.');return;}
  setBusy(true);setStatus('');setBackupUri(null);
  try{
   const encrypted=await encryptBackup(await createBackupSnapshot(),passphrase,size=>Crypto.getRandomBytes(size));
   if(!FileSystem.cacheDirectory)throw new Error('Private cache storage is unavailable on this device.');
   const uri=FileSystem.cacheDirectory+'mood-insight-backup-'+new Date().toISOString().slice(0,10)+'.mibak';
   await FileSystem.writeAsStringAsync(uri,encrypted,{encoding:FileSystem.EncodingType.UTF8});
   setBackupUri(uri);
   setStatus('Encrypted backup prepared. Your file is ready in private app storage. Share it when you are ready; keep the passphrase separately.');
   setPassphrase('');setConfirm('');
  }catch(e){Alert.alert('Backup could not be exported',e instanceof Error?e.message:'Please try again.');}
  finally{setBusy(false);}
 };
 const shareBackup=async()=>{
  if(!backupUri||busy)return;
  try{
   if(!(await Sharing.isAvailableAsync()))throw new Error('The system share sheet is unavailable on this device.');
   await Sharing.shareAsync(backupUri,{mimeType:'application/octet-stream',dialogTitle:'Save encrypted Mood Insight backup'});
  }catch(e){Alert.alert('Backup could not be shared',e instanceof Error?e.message:'Please try again.');}
 };
 const chooseRestore=async()=>{
  if(busy)return;
  if(passphrase.length<12){Alert.alert('Passphrase needed','Enter the original backup passphrase (at least 12 characters).');return;}
  setBusy(true);setStatus('');
  try{
   const picked=await DocumentPicker.getDocumentAsync({type:['application/json','text/plain','application/octet-stream'],copyToCacheDirectory:true,multiple:false});
   if(picked.canceled||!picked.assets?.[0])return;
   const file=picked.assets[0];
   if(typeof file.size==='number'&&file.size>10_000_000)throw new Error('Backup file is too large.');
   const raw=await FileSystem.readAsStringAsync(file.uri,{encoding:FileSystem.EncodingType.UTF8});
   const payload=await decryptBackup(raw,passphrase);
   setBusy(false);
   Alert.alert('Restore encrypted backup?',payload.entries.length+' check-ins and '+payload.sessions.length+' activity records were found. Missing dates will be merged. Existing same-day entries are kept; preferences will be restored from backup.',
    [{text:'Cancel',style:'cancel'},{text:'Merge backup',onPress:()=>void (async()=>{
      setBusy(true);
      try{const result=await mergeBackupSnapshot(payload);await refresh();setStatus('Restore complete: added '+result.entriesAdded+' check-ins and '+result.sessionsAdded+' activity records. Existing same-day entries were kept.');setPassphrase('');}
      catch(e){Alert.alert('Restore failed',e instanceof Error?e.message:'Your existing records were not intentionally replaced.');}
      finally{setBusy(false);}
    })()}]);
  }catch(e){setPassphrase('');Alert.alert('Backup could not be restored',e instanceof Error?e.message:'Please try again.');}
  finally{setBusy(false);}
 };
 return <Panel>
  <Text style={st.title}>Encrypted backup & restore</Text>
  <Text style={st.body}>Portable passphrase-protected backup using AES-256-GCM. It includes check-ins, journal, activity feedback and preferences. Nothing is uploaded to a server.</Text>
  <Text style={st.label}>BACKUP PASSPHRASE · 12+ CHARACTERS</Text>
  <TextInput testID="backup-passphrase-input" accessibilityLabel="Backup passphrase input" value={passphrase} onChangeText={setPassphrase} secureTextEntry autoCapitalize="none" autoCorrect={false} placeholder="Enter a strong passphrase" placeholderTextColor={colors.sub} style={{backgroundColor:colors.bg,color:colors.ink,padding:12,borderRadius:10}}/>
  <Text style={st.label}>CONFIRM PASSPHRASE FOR EXPORT</Text>
  <TextInput testID="backup-passphrase-confirm-input" accessibilityLabel="Confirm backup passphrase input" value={confirm} onChangeText={setConfirm} secureTextEntry autoCapitalize="none" autoCorrect={false} placeholder="Repeat passphrase for export" placeholderTextColor={colors.sub} style={{backgroundColor:colors.bg,color:colors.ink,padding:12,borderRadius:10}}/>
  <Action text={busy?'Preparing…':'Export encrypted backup'} onPress={()=>void exportNow()}/>
  {backupUri?<Action text="Share encrypted backup" onPress={()=>void shareBackup()}/>:null}
  <Action text={busy?'Working…':'Choose backup file to restore'} onPress={()=>void chooseRestore()}/>
  <Text style={st.sub}>Restore merges missing dates and keeps existing same-day check-ins. Preferences are restored from the backup. The passphrase is never saved; losing it means the backup cannot be recovered.</Text>
  {status?<Text selectable style={st.body}>{status}</Text>:null}
 </Panel>;
}
