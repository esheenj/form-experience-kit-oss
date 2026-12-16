import test from "node:test";
import assert from "node:assert/strict";
import {inspectOnboarding,OnboardingFault} from "../src/onboarding.mjs";
const sample=()=>[
 {id:"value-preview",title:"Preview fictional value",seconds:40,required:true,skippable:false,accountGate:false},
 {id:"create-account",title:"Create fictional account",seconds:110,required:true,skippable:false,accountGate:true},
 {id:"preferences",title:"Set fictional preferences",seconds:60,required:false,skippable:false,accountGate:false}
];
test("missing steps cannot become a zero-time or incomplete review",()=>{
 const fixtures=[Array(1),[,sample()[0]],[sample()[0],,sample()[1]],[sample()[0],,]];
 const inherited=Array(1);
 const prototype=Object.create(Array.prototype);
 prototype[0]=sample()[0];
 Object.setPrototypeOf(inherited,prototype);
 fixtures.push(inherited);
 for(const steps of fixtures)assert.throws(()=>inspectOnboarding(steps),
  error=>error instanceof OnboardingFault&&error.code==="INVALID_STEP_SHAPE");
});
test("dense frozen journeys retain every step and boundary duration",()=>{
 for(const count of [1,8]){
  const steps=Object.freeze(Array.from({length:count},(_,i)=>Object.freeze({
   ...sample()[0],id:`step-${i}`,seconds:i%2?600:0
  })));
  const report=inspectOnboarding(steps);
  assert.deepEqual(report.steps.map(step=>step.id),steps.map(step=>step.id));
  assert.equal(report.estimatedSeconds,count===1?0:2400);
  assert(report.steps.every(Object.isFrozen));
 }
});
test("returns explainable offline warnings, never fake observed conversion",()=>{
 const x=sample(),r=inspectOnboarding(x);
 assert.equal(r.estimatedSeconds,210);
 assert.equal(r.flagCount,4);
 assert.deepEqual(r.flags.map(f=>f.code),["LONG_STEP","EARLY_ACCOUNT_GATE","OPTIONAL_NOT_SKIPPABLE","LONG_JOURNEY"]);
 assert.equal(r.measuredConversion,false);
 assert.equal(r.actualUsabilityEvidence,false);
 assert.deepEqual(x,sample());
 assert(Object.isFrozen(r));
 assert(Object.isFrozen(r.flags));
});
test("supports no-flag example, early gate and a many-step journey",()=>{
 const x=sample().slice(0,1);
 assert.equal(inspectOnboarding(x).flagCount,0);
 x[0].accountGate=true;
 assert.equal(inspectOnboarding(x).flags[0].code,"EARLY_ACCOUNT_GATE");
 const long=Array.from({length:5},(_,i)=>({...sample()[0],id:"s"+String(i+100)}));
 assert.equal(inspectOnboarding(long).flags.at(-1).code,"LONG_JOURNEY");
 assert(inspectOnboarding(long).flags.some(f=>f.code==="MANY_STEPS"));
});
test("rejects fabricated impossible stages, unsafe shapes and policy conflicts",()=>{
 const fixtures=[
  [],Array(9).fill(sample()[0]),
  [{...sample()[0],id:"<img>" }],[{...sample()[0],seconds:Infinity}],
  [{...sample()[0],seconds:1.1}],[{...sample()[0],required:"true"}],
  [{...sample()[0],required:true,skippable:true}],
  [{...sample()[0],extra:"private"}],
  [Object.assign(Object.create(Date.prototype),sample()[0])],
  [sample()[0],sample()[0]]
 ];
 for(const bad of fixtures)assert.throws(()=>inspectOnboarding(bad),OnboardingFault);
});
test("markup-looking title remains literal data only",()=>{
 const x=sample();x[0].title='<img src=x onerror=alert(1)>';
 assert.equal(inspectOnboarding(x).steps[0].title,x[0].title);
});
test("only explicit skip paths remove estimated time from non-skippable steps",()=>{
 const x=sample();
 const before=inspectOnboarding(x);
 assert.equal(before.nonSkippableSeconds,210);
 assert.equal(before.skippableSeconds,0);
 x[2].skippable=true;
 const after=inspectOnboarding(x);
 assert.equal(after.nonSkippableSeconds,150);
 assert.equal(after.skippableSeconds,60);
 assert.equal(after.estimatedSeconds,210);
 assert(!after.flags.some(f=>f.code==="OPTIONAL_NOT_SKIPPABLE"));
 assert.equal(before.steps[2].skippable,false);
 // A required step cannot be relabeled as a saving through conflicting policy.
 x[0].skippable=true;
 assert.throws(()=>inspectOnboarding(x),error=>error.code==="CONFLICTING_POLICY");
});
test("timing partitions preserve zero and maximum bounds without mutating input",()=>{
 for(const seconds of [0,600]){
  for(const skippable of [false,true]){
   const steps=Object.freeze(Array.from({length:8},(_,i)=>Object.freeze({
    ...sample()[0],id:`step-${i}`,seconds,required:false,skippable
   })));
   const r=inspectOnboarding(steps);
   assert.equal(r.estimatedSeconds,8*seconds);
   assert.equal(r.skippableSeconds,skippable?8*seconds:0);
   assert.equal(r.nonSkippableSeconds,skippable?0:8*seconds);
   assert.equal(r.nonSkippableSeconds+r.skippableSeconds,r.estimatedSeconds);
   assert.deepEqual(r.steps,steps);
   assert.equal(r.actualUsabilityEvidence,false);
  }
 }
});

