import csv, json, os, time, warnings
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import joblib, numpy as np, sklearn, xgboost
from sklearn.base import clone
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from xgboost import XGBRegressor
warnings.filterwarnings('ignore')

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / 'data' / 'final' / 'geotwin_stage7_modeling_dataset_2021_2025.csv'
MANIFEST = ROOT / 'preprocessing' / 'geotwin_stage7_preprocessing_manifest.json'
RESULT_DIR = ROOT / 'results' / 'stage8_model_training'
MODEL_DIR = ROOT / 'models'
RESULT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)
manifest=json.load(open(MANIFEST,encoding='utf-8'))
primary=manifest['primary_feature_set']; extended=manifest['extended_feature_set']
cols=['dataset_split','analysis_year','spatial_cv_fold','spatial_block_id','cell_id','landsat_scene_id','landsat_date','scene_balanced_weight','LST_C']+extended
raw={c:[] for c in cols}
with open(INPUT,newline='',encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        for c in cols: raw[c].append(row[c])
split=np.array(raw['dataset_split'],object); year=np.array(raw['analysis_year'],int)
fold=np.array(raw['spatial_cv_fold'],int); block=np.array(raw['spatial_block_id'],object)
cell=np.array(raw['cell_id'],object); scene=np.array(raw['landsat_scene_id'],object)
date=np.array(raw['landsat_date'],object); weights=np.array(raw['scene_balanced_weight'],float)
y=np.array(raw['LST_C'],float)
X_primary=np.column_stack([np.array(raw[c],float) for c in primary])
X_extended=np.column_stack([np.array(raw[c],float) for c in extended])
idx_train=np.where(split=='train')[0]; idx_val=np.where(split=='validation')[0]
idx_test=np.where(split=='test')[0]; idx_trainval=np.where((split=='train')|(split=='validation'))[0]

def metric_dict(y_true,y_pred,sample_weight,scene_ids):
    y_true=np.asarray(y_true); y_pred=np.asarray(y_pred); err=y_pred-y_true
    scene_mae=[]; scene_rmse=[]; actual_means=[]; pred_means=[]
    for scene_id in np.unique(scene_ids):
        m=scene_ids==scene_id; e=err[m]
        scene_mae.append(float(np.mean(np.abs(e))))
        scene_rmse.append(float(np.sqrt(np.mean(e**2))))
        actual_means.append(float(np.mean(y_true[m])))
        pred_means.append(float(np.mean(y_pred[m])))
    return {'n_records':int(len(y_true)),'n_scenes':int(len(np.unique(scene_ids))),
            'pixel_mae':float(np.mean(np.abs(err))),'pixel_rmse':float(np.sqrt(np.mean(err**2))),
            'pixel_r2':float(r2_score(y_true,y_pred)),'weighted_mae':float(np.average(np.abs(err),weights=sample_weight)),
            'weighted_rmse':float(np.sqrt(np.average(err**2,weights=sample_weight))),
            'scene_macro_mae':float(np.mean(scene_mae)),'scene_macro_rmse':float(np.mean(scene_rmse)),
            'scene_mean_mae':float(mean_absolute_error(actual_means,pred_means)),'bias_c':float(np.mean(err))}

model_specs={
'Multiple Linear Regression':('primary',LinearRegression()),
'Random Forest':('primary',RandomForestRegressor(n_estimators=110,max_depth=22,min_samples_leaf=4,max_features=.8,n_jobs=-1,random_state=42)),
'XGBoost Primary':('primary',XGBRegressor(n_estimators=120,max_depth=6,learning_rate=.05,subsample=.9,colsample_bytree=.9,reg_lambda=1.0,objective='reg:squarederror',tree_method='hist',n_jobs=4,random_state=42)),
'XGBoost Extended':('extended',XGBRegressor(n_estimators=150,max_depth=6,learning_rate=.045,subsample=.9,colsample_bytree=.9,reg_lambda=1.2,objective='reg:squarederror',tree_method='hist',n_jobs=4,random_state=42))}
def matrix(panel): return X_primary if panel=='primary' else X_extended
def write_rows(path,rows):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

start=time.time(); cv_rows=[]
oof=np.empty(len(idx_train))
for cvf in sorted(np.unique(fold[idx_train])):
    fit_idx=idx_train[fold[idx_train]!=cvf]; eval_idx=idx_train[fold[idx_train]==cvf]
    mu=float(np.average(y[fit_idx],weights=weights[fit_idx])); pred=np.full(len(eval_idx),mu)
    oof[np.where(fold[idx_train]==cvf)[0]]=pred
    cv_rows.append({'model':'Global Mean Baseline','fold':int(cvf),**metric_dict(y[eval_idx],pred,weights[eval_idx],scene[eval_idx])})
cv_rows.append({'model':'Global Mean Baseline','fold':'OOF',**metric_dict(y[idx_train],oof,weights[idx_train],scene[idx_train])})
for model_name,(panel,estimator) in model_specs.items():
    X=matrix(panel); oof=np.empty(len(idx_train))
    for cvf in sorted(np.unique(fold[idx_train])):
        fit_idx=idx_train[fold[idx_train]!=cvf]; eval_idx=idx_train[fold[idx_train]==cvf]
        model=clone(estimator); model.fit(X[fit_idx],y[fit_idx],sample_weight=weights[fit_idx])
        pred=model.predict(X[eval_idx]); oof[np.where(fold[idx_train]==cvf)[0]]=pred
        cv_rows.append({'model':model_name,'fold':int(cvf),**metric_dict(y[eval_idx],pred,weights[eval_idx],scene[eval_idx])})
    cv_rows.append({'model':model_name,'fold':'OOF',**metric_dict(y[idx_train],oof,weights[idx_train],scene[idx_train])})
    print('CV completed:',model_name,round(time.time()-start,1),flush=True)
validation_metrics=[]; validation_predictions={}; train_models={}
train_mean=float(np.average(y[idx_train],weights=weights[idx_train]))
pred=np.full(len(idx_val),train_mean); validation_predictions['Global Mean Baseline']=pred
validation_metrics.append({'model':'Global Mean Baseline','evaluation_set':'2024 validation',**metric_dict(y[idx_val],pred,weights[idx_val],scene[idx_val])})
num=defaultdict(float); den=defaultdict(float)
for i in idx_train: num[cell[i]]+=weights[i]*y[i]; den[cell[i]]+=weights[i]
cm={k:num[k]/den[k] for k in num}
pred=np.array([cm.get(cell[i],train_mean) for i in idx_val]); validation_predictions['Cell Climatology Baseline']=pred
validation_metrics.append({'model':'Cell Climatology Baseline','evaluation_set':'2024 validation',**metric_dict(y[idx_val],pred,weights[idx_val],scene[idx_val])})
for model_name,(panel,estimator) in model_specs.items():
    X=matrix(panel); model=clone(estimator); model.fit(X[idx_train],y[idx_train],sample_weight=weights[idx_train])
    pred=model.predict(X[idx_val]); train_models[model_name]=model; validation_predictions[model_name]=pred
    validation_metrics.append({'model':model_name,'evaluation_set':'2024 validation',**metric_dict(y[idx_val],pred,weights[idx_val],scene[idx_val])})
eligible=[m for m in validation_metrics if m['model'] in model_specs]
selected_model=sorted(eligible,key=lambda m:(m['scene_macro_mae'],m['pixel_rmse']))[0]['model']

test_metrics=[]; test_predictions={}; final_models={}
trainval_mean=float(np.average(y[idx_trainval],weights=weights[idx_trainval]))
pred=np.full(len(idx_test),trainval_mean); test_predictions['Global Mean Baseline']=pred
test_metrics.append({'model':'Global Mean Baseline','evaluation_set':'2025 independent test',**metric_dict(y[idx_test],pred,weights[idx_test],scene[idx_test])})
num=defaultdict(float); den=defaultdict(float)
for i in idx_trainval: num[cell[i]]+=weights[i]*y[i]; den[cell[i]]+=weights[i]
cm={k:num[k]/den[k] for k in num}
pred=np.array([cm.get(cell[i],trainval_mean) for i in idx_test]); test_predictions['Cell Climatology Baseline']=pred
test_metrics.append({'model':'Cell Climatology Baseline','evaluation_set':'2025 independent test',**metric_dict(y[idx_test],pred,weights[idx_test],scene[idx_test])})
for model_name,(panel,estimator) in model_specs.items():
    X=matrix(panel); model=clone(estimator); model.fit(X[idx_trainval],y[idx_trainval],sample_weight=weights[idx_trainval])
    pred=model.predict(X[idx_test]); final_models[model_name]=model; test_predictions[model_name]=pred
    test_metrics.append({'model':model_name,'evaluation_set':'2025 independent test',**metric_dict(y[idx_test],pred,weights[idx_test],scene[idx_test])})

selected_panel=model_specs[selected_model][0]
selected_features=primary if selected_panel=='primary' else extended
selected_X=matrix(selected_panel); rng=np.random.default_rng(42)
imp_idx=idx_val if len(idx_val)<=12000 else rng.choice(idx_val,12000,replace=False)
perm=permutation_importance(train_models[selected_model],selected_X[imp_idx],y[imp_idx],scoring='neg_mean_absolute_error',n_repeats=3,random_state=42,n_jobs=-1,sample_weight=weights[imp_idx])
importance_rows=[{'feature':f,'permutation_mae_increase_mean':float(a),'permutation_mae_increase_std':float(b)} for f,a,b in zip(selected_features,perm.importances_mean,perm.importances_std)]
importance_rows.sort(key=lambda r:r['permutation_mae_increase_mean'],reverse=True)

scene_rows=[]
for evaluation_set,indices,predictions in [('2024 validation',idx_val,validation_predictions[selected_model]),('2025 independent test',idx_test,test_predictions[selected_model])]:
    ss=scene[indices]; yy=y[indices]
    for scene_id in np.unique(ss):
        m=ss==scene_id; yt=yy[m]; yp=predictions[m]
        scene_rows.append({'evaluation_set':evaluation_set,'landsat_scene_id':scene_id,'landsat_date':date[indices][m][0],'analysis_year':int(year[indices][m][0]),'n_records':int(np.sum(m)),
                           'actual_mean_lst_c':float(np.mean(yt)),'predicted_mean_lst_c':float(np.mean(yp)),'scene_bias_c':float(np.mean(yp-yt)),
                           'scene_pixel_mae':float(np.mean(np.abs(yp-yt))),'scene_pixel_rmse':float(np.sqrt(np.mean((yp-yt)**2))),'scene_pixel_r2':float(r2_score(yt,yp))})
prediction_rows=[]
order=['Global Mean Baseline','Cell Climatology Baseline','Multiple Linear Regression','Random Forest','XGBoost Primary','XGBoost Extended']
for evaluation_set,indices,pmap in [('2024 validation',idx_val,validation_predictions),('2025 independent test',idx_test,test_predictions)]:
    for pos,gidx in enumerate(indices):
        row={'evaluation_set':evaluation_set,'analysis_year':int(year[gidx]),'landsat_scene_id':scene[gidx],'landsat_date':date[gidx],
             'cell_id':cell[gidx],'spatial_block_id':block[gidx],'actual_LST_C':float(y[gidx]),'scene_balanced_weight':float(weights[gidx])}
        for name in order: row['pred_'+name.lower().replace(' ','_')]=float(pmap[name][pos])
        prediction_rows.append(row)

write_rows(RESULT_DIR / 'geotwin_stage8_spatial_cv_results.csv',cv_rows)
write_rows(RESULT_DIR / 'geotwin_stage8_model_metrics.csv',validation_metrics+test_metrics)
write_rows(RESULT_DIR / 'geotwin_stage8_selected_model_scene_metrics.csv',scene_rows)
write_rows(RESULT_DIR / 'geotwin_stage8_feature_importance.csv',importance_rows)
write_rows(RESULT_DIR / 'geotwin_stage8_validation_test_predictions.csv',prediction_rows)

bundle={'stage':'Stage 8 - Baseline and GeoAI model training','selected_model_name':selected_model,
        'selection_rule':'lowest 2024 validation scene_macro_mae; pixel_rmse as tiebreaker',
        'feature_panel':selected_panel,'features':selected_features,
        'model_fit_2021_2023':train_models[selected_model],
        'model_fit_2021_2024_for_2025_test':final_models[selected_model],
        'target':'LST_C','scene_weight_column':'scene_balanced_weight','random_seed':42}
joblib.dump(bundle, MODEL_DIR / 'geotwin_stage8_selected_model_bundle.joblib', compress=3)

cv_oof={r['model']:r for r in cv_rows if str(r['fold'])=='OOF'}
val_lookup={r['model']:r for r in validation_metrics}; test_lookup={r['model']:r for r in test_metrics}
result_manifest={'stage':'Stage 8 - Baseline and GeoAI model training','created_at':datetime.now().isoformat(timespec='seconds'),
'input_file':os.path.basename(INPUT),'records':{'train':int(len(idx_train)),'validation':int(len(idx_val)),'test':int(len(idx_test))},
'spatial_cv_folds':5,'selection_data':'2024 validation only','independent_test':'2025','selection_metric':'scene_macro_mae',
'selected_model':selected_model,'selected_feature_panel':selected_panel,'selected_features':selected_features,
'model_hyperparameters':{n:e.get_params() for n,(_,e) in model_specs.items()},
'selected_model_metrics':{'spatial_cv_oof':cv_oof[selected_model],'validation_2024':val_lookup[selected_model],'test_2025':test_lookup[selected_model]},
'software':{'python':os.sys.version.split()[0],'numpy':np.__version__,'scikit_learn':sklearn.__version__,'xgboost':xgboost.__version__},
'runtime_seconds':float(time.time()-start),'notes':['Spatial cross-validation used Stage 7 spatial_cv_fold assignments.','All model fitting used scene_balanced_weight.','The 2025 test set was not used for model selection.','Cell climatology is a site-specific temporal baseline and was not eligible for model selection.']}
with open(RESULT_DIR / 'geotwin_stage8_model_manifest.json','w',encoding='utf-8') as f: json.dump(result_manifest,f,indent=2)
print('Selected model:',selected_model)
print('Validation scene macro MAE:',val_lookup[selected_model]['scene_macro_mae'])
print('Test pixel RMSE:',test_lookup[selected_model]['pixel_rmse'])
print('Test pixel R2:',test_lookup[selected_model]['pixel_r2'])
print('Runtime seconds:',round(time.time()-start,1))
