# D425 疲労計算をColab T4で再実行する

[Actions](https://github.com/MesiTaberu/fusion-calculix/actions/workflows/d425-gpu.yml) の Run workflow で main を選ぶ。[初回実測](https://github.com/MesiTaberu/fusion-calculix/actions/runs/50598950929) ・ [JSON](d425_gpu.json) ・ [入力](https://github.com/MesiTaberu/fusion-calculix/releases/tag/d425-durability-01)

同一Colab上で6ケース×16,838要素×4積分点を倍精度で比較。初回CPU 0.087秒、T4 4.016秒。続く5回の中央値はCPU 85.36 ms、T4 18.19 ms。GPUへの入出力転送込み、ネットワーク・起動・参照値との照合を除外。全ジョブ52秒。初回費用を回収するには同一プロセスで約60回が目安。GPU利用中1.32 CU/h、解放後0セッション。残高反映に遅延の可能性あり。

対象はSS400の最大主平均応力、Goodman補正とMiner累積。CalculiXの非線形求解はCPU。入力はリリース01のAメッシュで、基準とdaily各ケースの鋼板応力6成分、10年回数、物性値、従来の固有値解による参照値を収録。別設計では新たに解析し、同一メッシュを照合した入力とSHA256を更新する。寿命推定の適用限界は[耐久報告](https://github.com/MesiTaberu/fusion-calculix/blob/d425-durability-01/docs/results/durability/README.md)参照。

公式[Colab CLI](https://github.com/googlecolab/google-colab-cli) 0.8.1。colab-fem のADCと COLAB_USE_PREPAID=true が必要。残高2 CU未満、既存セッション、消費中の場合は開始しない。割当直後の速度が0以下または5 CU/h超なら中止。停止失敗・強制キャンセル時にはColabのセッション管理を確認。ランタイム内のNumPyやCuPyは実測版をJSONに記録し、更新による差を全点比較で検出する。
