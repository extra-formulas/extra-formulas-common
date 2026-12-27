# extra-formulas common code
Common code for SaltStack extra-formulas

## load_config.jinja
This Jinja script loads and merges/flattens values from different sources. It's a generalized version of the `map.jinja` script used in SaltStack formulas. Because of the technology involved, there are no "parameters" to "pass" to the script. Instead the "context" is passed. You need to declare the "parameters" and then "call/import" the script. It expects your default files to live in a `defaults` directory in the root module, for cases with submodules, otherwise simply "the module".

The declaration is a simple variable called `default_sources`. It should be a dictionary containing certain values:
### module
 Can be a string or a list of strings (a string is converted to a list with a single element). It's the "path" of the module to load values for. This is how submodules are supported.
### defaults
 It's a boolean flag to request loading the values from the `defaults.yaml` file. These values will apply in ALL cases, including submodules. These usually include settings that MUST be present for the formula to work, and are the software global defaults or a "safe" assumption/guess.
### pillar
 It's a boolean flag to request loading the values from the pillar. It's merged AS IS; no lookup pattern, the base pillar is loaded into the resulting object.
### grains
 This is a list of all the grains that will be used to add values to the result; the files/values will be loaded and applied in the same order that they appear in the list. Each file should be exactly the name of the grain with the `.yaml` suffix.

### Basic example

Directory structure:
```
- spam
  - defaults
    - defaults.yaml
    - os.yaml
    - os_family.yaml
    - osfinger.yaml
  - init.sls
```

The `init.sls` file should start with something like this:
```
{%- set default_sources = {'module' : 'spam', 'defaults' : True, 'pillar' : True, 'grains' : ['os_family', 'os', 'osfinger']} %}
{%- from "extra_formulas_common/load_config.jinja" import config as spam with context %}

{%- if spam.use is defined %}
...
```

### Submodule example

Directory structure:
```
- foo
  - bar
    - init.sls
  - defaults
    - defaults.yaml
    - os.yaml
    - os_family.yaml
    - osfinger.yaml
  - init.sls
```

The `bar/init.sls` file should start with something like this:
```
{%- set default_sources = {'module' : ['foo', 'bar'], 'defaults' : True, 'pillar' : True, 'grains' : ['os_family', 'os', 'osfinger']} %}
{%- from "extra_formulas_common/load_config.jinja" import config as bar with context %}

{%- if bar.use is defined %}
...
```

## rpm_ execution module

Extra functionality related to the rpm module, mostly to manage the GPG keys in the RPM database.

GPG keys are inspected by importing them into a throwaway RPM database, so the key names always match what the local `rpm` produces (the short key ID on RPM 4, the full fingerprint on RPM 6), and any key format that `rpm` understands (like OpenPGP v6 keys) works. GnuPG isn't needed.

A key source can be a key file or the key content itself:
- `key_file`: a plain path, a `file://` URL, or any URL that `cp.cache_file` can fetch (`salt://`, `http://`, `https://`, `ftp://`, ...). This means the value of `gpgkey` in a repo definition can be used as is (one URL at a time).
- `key_content`: the key, as text.

A key file can contain several keys; every function works with all of them.

### Functions
- `key_details(key_file=None, key_content=None)`: the keys contained in the source, as a dict of rpm name (`gpg-pubkey-<id>-<release>`) to summary. Nothing is changed on the system.
- `import_gpg_key(key_file=None, key_content=None)`: import the keys into the RPM database. Returns the sorted list of their rpm names.
- `list_gpg_keys(key_id=None)`: the keys in the RPM database, as a dict of rpm name to summary. With `key_id` (the part after `gpg-pubkey-`), only the matching ones.
- `remove_gpg_key(key_id=None, key_file=None, key_content=None)`: remove a key by its ID, or the keys contained in a source. Returns the sorted list of rpm names removed.
- `run(*params, **kwargs)`: run `rpm` (without a shell) with the given parameters; keyword arguments become `--key=value`. Returns the `cmd.run_all` result.

Example:
```
salt '*' rpm_.key_details key_file=https://packages.broadcom.com/artifactory/api/security/keypair/SaltProjectKey/public
```

## rpm_ state module

States to manage the GPG keys in the RPM database. Both take exactly one of `key_path` (a path or URL, as `key_file` above) or `key_content`, and act on every key contained in it. Test mode is supported.

- `imported_gpg_key`: make sure the keys are in the RPM database. Only the missing keys are reported in `changes`, under `added`.
- `removed_gpg_key`: make sure the keys are not in the RPM database. The removed keys are reported in `changes`, under `removed`.

Example:
```
rocky_key:
  rpm_.imported_gpg_key:
    - key_path: file:///etc/pki/rpm-gpg/RPM-GPG-KEY-Rocky-10

salt_key:
  rpm_.imported_gpg_key:
    - key_path: https://packages.broadcom.com/artifactory/api/security/keypair/SaltProjectKey/public

old_key:
  rpm_.removed_gpg_key:
    - key_content: |
        -----BEGIN PGP PUBLIC KEY BLOCK-----
        ...
        -----END PGP PUBLIC KEY BLOCK-----
```
