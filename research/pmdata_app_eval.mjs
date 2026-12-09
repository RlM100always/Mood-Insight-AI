import fs from 'node:fs';
import {evaluatePersonalMood} from '../mobile/src/ml/personal.ts';
const users=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
let statuses={},evaluated=0,n=0,accuracy=0,baseline=0,mae=0,baselineMae=0;
for(const entries of users){
 const report=evaluatePersonalMood(entries,entries.at(-1).day);
 statuses[report.status]=(statuses[report.status]||0)+1;
 if(report.modelAccuracy!==null && report.baselineAccuracy!==null){
   evaluated++; n+=report.holdout;
   accuracy+=report.modelAccuracy*report.holdout;
   baseline+=report.baselineAccuracy*report.holdout;
   mae+=report.modelMae*report.holdout;
   baselineMae+=report.baselineMae*report.holdout;
 }
}
console.log(JSON.stringify({module:'mobile/src/ml/personal.ts',participants:users.length,evaluated_participants:evaluated,holdout_pairs:n,status_counts:statuses,
 weighted_accuracy:n?accuracy/n:null,weighted_majority_baseline_accuracy:n?baseline/n:null,weighted_mae:n?mae/n:null,weighted_majority_baseline_mae:n?baselineMae/n:null,
 note:'Actual app algorithm evaluated offline with published external histories; not live user input or production forecast. No individual estimates retained.'}));