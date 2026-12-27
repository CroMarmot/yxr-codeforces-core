=======
发布
=======


参考 https://packaging.python.org/en/latest/specifications/pypirc/ 配置 `~/.pypirc`

.. code-block::

  rm -rf dist/
  hatch build
  twine check dist/*
  tar -ztvf ./dist/yxr_codeforces_core-*.tar.gz
  # 上传到测试服务器
  twine upload --repository testpypi dist/*
  pip install --index-url https://test.pypi.org/simple/ --no-deps yxr-codeforces-core==<VERSION>
  ...
  # 正式上传
  twine upload dist/*
  # 如果使用了 pip 镜像，可以通过指定官方 pypi 来验证上传是否成功
  pip install --index-url https://pypi.org/simple/ yxr-codeforces-core==<VERSION>
